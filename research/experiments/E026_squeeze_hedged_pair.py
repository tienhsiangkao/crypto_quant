"""E026 — Squeeze-hedged first-shortability short (pair trade), hourly paths. DISCOVERY design.

Pre-declared (2026-11-29, before any output):
  events   E024 FIRST events (selection HIGH: runup_mkt >= 0.5398, or ALL)
  hedge    long an equal-weight basket of up to 20 OTHER coins from the top-200 universe at d0 with the
           highest market-adjusted 30-day run-up (top quintile, capped at 20) — the "crowded pumped alt"
           factor that should co-move with squeezes
  trade    dollar-neutral: short event coin (notional 1), long basket (notional 1); entry 01:00 UTC
           day+1, time exit 01:00 day+31; stop on pair P&L <= -X checked hourly, filled at that hour's
           pair value minus 1% (gap/slippage)
  costs    30 bp/side on both legs; funding on the short leg for Binance-first events
  configs  {HIGH, ALL} x X in {25%, 40%, none}  (6 configs, no extension)
  primary  HIGH, X = 40%
  gate     primary mean P&L > 0 with t >= 2.0, median > 0, worst event >= -60%
Diagnostics: correlation of event-coin and basket hourly returns over the holding period; std of pair
P&L vs naked BTC-hedged short (E025 same events).
Reproduce: python -m research.experiments.E026_squeeze_hedged_pair discovery
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from research.experiments.E025_tail_controlled_short import CUT, MAP, hourly
from src.data.store import PROC
from src.data.xs_panel import build

ROOT = Path(__file__).resolve().parents[2]
STOPS = (0.25, 0.40, None)
COST = 30.0
_cache = {}


def h(sym):
    if sym not in _cache:
        _cache[sym] = hourly(sym).close
    return _cache[sym]


def run(partition="discovery"):
    E = pd.read_csv(ROOT / f"research/experiments/E024_{partition}_events.csv", parse_dates=["d0"])
    E = E[E.kind == "FIRST"].copy()
    X_ = build(top_n=200, rank_min=1, symbols="all")
    R, U = X_["R"], X_["U"]
    mkt = R.where(U).mean(axis=1)
    run30 = (R.sub(mkt, axis=0)).rolling(30, min_periods=24).sum()
    paths = []
    for _, ev in E.iterrows():
        d0 = ev.d0
        t_in, t_out = d0 + pd.Timedelta(days=1, hours=1), d0 + pd.Timedelta(days=31, hours=1)
        cand = run30.loc[d0 - pd.Timedelta(days=1)].where(U.loc[d0 - pd.Timedelta(days=1)]).drop(ev.coin, errors="ignore").dropna()
        cand = cand[cand >= cand.quantile(0.8)].sort_values(ascending=False).head(20)
        legs = []
        for s in cand.index:
            try:
                c = h(s)
            except FileNotFoundError:
                continue
            seg = c.loc[(c.index >= t_in) & (c.index <= t_out)]
            if len(seg) > 0.9 * 721 and t_in in seg.index:
                legs.append((seg / seg.loc[t_in]).rename(s))
        coin = h(ev.coin)
        if t_in not in coin.index or t_out not in coin.index or len(legs) < 5:
            continue
        cseg = coin.loc[(coin.index >= t_in) & (coin.index <= t_out)]
        B = pd.concat(legs, axis=1).reindex(cseg.index).ffill().mean(axis=1)   # equal-weight buy-and-hold basket
        Cn = cseg / cseg.loc[t_in]
        pair = -(Cn - 1) + (B - 1)                                              # dollar-neutral pair P&L path
        fund = 0.0
        if ev.venue == "binance" and ev.coin in MAP:
            fp = PROC / f"um_{MAP[ev.coin]}_funding.parquet"
            if fp.exists():
                f = pd.read_parquet(fp).funding_rate
                fund = f[(f.index > t_in) & (f.index <= t_out)]
        rc = np.log(Cn).diff().dropna()
        rbk = np.log(B).diff().dropna()
        paths.append(dict(ev=ev, pair=pair, fund=fund, corr=float(rc.corr(rbk)), n_legs=len(legs),
                          naked=-(Cn - 1)))
    res = {"partition": partition, "n_events_with_basket": len(paths),
           "median_corr_coin_vs_basket_hourly": round(float(np.median([p["corr"] for p in paths])), 3),
           "mean_basket_size": round(float(np.mean([p["n_legs"] for p in paths])), 1), "configs": {}}
    rows = []
    for p in paths:
        ev = p["ev"]
        for X in STOPS:
            pair = p["pair"]
            exit_t = pair.index[-1]
            val = pair.iloc[-1]
            stopped = False
            if X is not None:
                hit = pair.index[pair.values <= -X]
                if len(hit):
                    exit_t, val, stopped = hit[0], pair.loc[hit[0]] - 0.01, True
            fund = float(p["fund"][p["fund"].index <= exit_t].sum()) if isinstance(p["fund"], pd.Series) else 0.0
            pnl = val + fund - 4 * COST / 1e4
            rows.append(dict(coin=ev.coin, d0=ev.d0, high=ev.runup_mkt >= CUT, stop=X, pnl=pnl, stopped=stopped,
                             naked_final=float(p["naked"].iloc[-1]), basket_final=float(p["pair"].iloc[-1] - p["naked"].iloc[-1])))
    T = pd.DataFrame(rows)
    T.to_csv(ROOT / f"research/experiments/E026_{partition}_trades.csv", index=False)
    for sel in ("HIGH", "ALL"):
        for X in STOPS:
            g = T[(T.stop.isna() if X is None else T.stop == X) & (T.high if sel == "HIGH" else True)]
            name = f"{sel}_stop{'none' if X is None else int(X * 100)}"
            res["configs"][name] = dict(n=len(g), mean=round(float(g.pnl.mean()), 4), median=round(float(g.pnl.median()), 4),
                                        t=round(float(g.pnl.mean() / (g.pnl.std() / np.sqrt(len(g)))), 2),
                                        hit=round(float((g.pnl > 0).mean()), 3), worst=round(float(g.pnl.min()), 4),
                                        stopped=round(float(g.stopped.mean()), 3), std=round(float(g.pnl.std()), 4),
                                        naked_std=round(float(g.naked_final.std()), 4), naked_worst=round(float(g.naked_final.min()), 4))
            print(name, res["configs"][name], flush=True)
    p = res["configs"]["HIGH_stop40"]
    res["gate_pass"] = bool(p["mean"] > 0 and p["t"] >= 2.0 and p["median"] > 0 and p["worst"] >= -0.60)
    print("median hourly corr coin vs basket:", res["median_corr_coin_vs_basket_hourly"], "| gate_pass:", res["gate_pass"])
    (ROOT / f"research/experiments/E026_{partition}_results.json").write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
