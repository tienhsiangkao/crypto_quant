"""E025 — Tail-controlled short at first shortability (H011 events), hourly-path simulation.

Events: E024 FIRST events (first perp on Binance or Bybit; >= 60d Binance spot history).
Entry: short at the 01:00 UTC close of day+1 (Binance spot hourly close as price proxy; Binance-first
       events are tradable on the Binance perp, Bybit-first events on Bybit — proxy only).
Exit:  time exit at 01:00 UTC of day+31, or STOP: if an hourly HIGH >= entry*(1+X), exit at
       max(entry*(1+X), that hour's close) * 1.01 (gap + slippage penalty).
Hedge: long BTC with notional = pre-event beta (floored at 0), same holding period.
Funding: actual Binance funding for Binance-first events while held (short receives positive);
       zero for Bybit-first events (unavailable). Costs: 30 bp per side on the coin, 5.5 bp on BTC.
Risk unit: R = |loss at stop| ≈ X + 1% + costs; for no-stop, nominal risk 100%. R-multiple = P&L / risk.
Pre-declared configurations: stop X in {15%, 25%, 40%, none} x selection in {HIGH (runup_mkt >= 0.5398),
ALL}; extended after the first discovery run (documented) with entry day in {1, 3, 7} -> 24 configs total.
Reproduce: python -m research.experiments.E025_tail_controlled_short discovery
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from src.data.store import PROC
from src.data.xs_panel import build

ROOT = Path(__file__).resolve().parents[2]
STOPS = (0.15, 0.25, 0.40, None)
CUT = 0.5398
COST, COST_BTC = 30.0, 5.5
MAP = json.loads((ROOT / "data/manifests/spot_perp_map_2026-11-29.json").read_text())["spot_to_perp"]


def hourly(sym):
    k = pd.read_parquet(PROC / f"spot_{sym}_1h.parquet", columns=["high", "close"])
    k.index = k.index + pd.Timedelta(hours=1)  # stamp at bar close
    return k


def simulate(ev, X, btc, beta, entry_day=1):
    k = hourly(ev.coin)
    t_in = ev.d0 + pd.Timedelta(days=entry_day, hours=1)
    t_out = ev.d0 + pd.Timedelta(days=31, hours=1)
    if t_in not in k.index or t_out not in k.index or t_in not in btc.index or t_out not in btc.index:
        return None
    entry = k.close.loc[t_in]
    path = k.loc[(k.index > t_in) & (k.index <= t_out)]
    exit_t, exit_px, stopped = t_out, k.close.loc[t_out], False
    if X is not None:
        lvl = entry * (1 + X)
        hit = path.index[path.high.values >= lvl]
        if len(hit):
            exit_t = hit[0]
            exit_px = max(lvl, path.close.loc[exit_t]) * 1.01
            stopped = True
    coin_ret = -(exit_px / entry - 1)
    b_exit = btc.close.asof(exit_t)
    hedge = beta * (b_exit / btc.close.loc[t_in] - 1)
    fund = 0.0
    if ev.venue == "binance" and ev.coin in MAP:
        fp = PROC / f"um_{MAP[ev.coin]}_funding.parquet"
        if fp.exists():
            f = pd.read_parquet(fp).funding_rate
            fund = float(f[(f.index > t_in) & (f.index <= exit_t)].sum())
    pnl = coin_ret + hedge + fund - 2 * COST / 1e4 - 2 * beta * COST_BTC / 1e4
    risk = (X + 0.01 + 2 * COST / 1e4) if X is not None else 1.0
    return dict(pnl=pnl, R=pnl / risk, stopped=stopped, days_held=(exit_t - t_in).total_seconds() / 86400,
                coin_ret=coin_ret, hedge=hedge, funding=fund)


def run(partition="discovery", entry_days=(1,)):
    E = pd.read_csv(ROOT / f"research/experiments/E024_{partition}_events.csv", parse_dates=["d0"])
    E = E[E.kind == "FIRST"].copy()
    X_ = build(top_n=200, rank_min=1, symbols="all")
    R = X_["R"]
    rb = R["BTCUSDT"]
    btc = hourly("BTCUSDT")
    betas = {}
    for _, ev in E.iterrows():
        i0 = R.index.get_loc(ev.d0)
        rr, bb = R[ev.coin].iloc[i0 - 90: i0 - 30], rb.iloc[i0 - 90: i0 - 30]
        ok = rr.notna() & bb.notna()
        betas[(ev.coin, ev.d0)] = max(0.0, float(np.cov(rr[ok], bb[ok])[0, 1] / bb[ok].var())) if ok.sum() > 30 else 1.0
    res = {"partition": partition, "configs": {}}
    trades = []
    for sel in ("HIGH", "ALL"):
        Es = E[E.runup_mkt >= CUT] if sel == "HIGH" else E
        for X, ed in [(x, e) for e in entry_days for x in STOPS]:
            rows = []
            for _, ev in Es.iterrows():
                r = simulate(ev, X, btc, betas[(ev.coin, ev.d0)], entry_day=ed)
                if r:
                    rows.append(dict(coin=ev.coin, d0=ev.d0, venue=ev.venue, sel=sel, stop=X, entry_day=ed, **r))
            T = pd.DataFrame(rows)
            trades.append(T)
            name = f"{sel}_entry{ed}_stop{'none' if X is None else int(X * 100)}"
            yrs = (Es.d0.max() - Es.d0.min()).days / 365.25 or 1.0
            res["configs"][name] = dict(
                n=len(T), mean_pnl=round(float(T.pnl.mean()), 4), median_pnl=round(float(T.pnl.median()), 4),
                hit=round(float((T.pnl > 0).mean()), 3), worst=round(float(T.pnl.min()), 4), best=round(float(T.pnl.max()), 4),
                mean_R=round(float(T.R.mean()), 3), median_R=round(float(T.R.median()), 3),
                R_t=round(float(T.R.mean() / (T.R.std() / np.sqrt(len(T)))), 2),
                stopped_frac=round(float(T.stopped.mean()), 3), mean_funding=round(float(T.funding.mean()), 4),
                events_per_year=round(len(T) / yrs, 1),
                # 1% of capital risked per event, events summed (they rarely overlap): annual return on capital
                ann_return_at_1pct_risk=round(float(T.R.mean() * 0.01 * len(T) / yrs), 4))
            print(name, res["configs"][name], flush=True)
    pd.concat(trades).to_csv(ROOT / f"research/experiments/E025_{partition}_trades.csv", index=False)
    (ROOT / f"research/experiments/E025_{partition}_results.json").write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    # search extension (documented 2026-11-29): delayed entry after the post-listing squeeze phase
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery", entry_days=(1, 3, 7))
