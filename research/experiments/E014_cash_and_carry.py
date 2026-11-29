"""E014 — Cash-and-carry funding harvest: long spot + short USD-M perp, same coin, equal notional.

Spec (fixed before looking at P&L, 2026-11-29):
  universe   point-in-time top-40 perps by trailing-30d perp volume, age >= 30d, with Binance spot
  signal     f7 = sum of funding settlements over the trailing 7 days (known at Monday 00:00 UTC)
  rule       weekly (Mon): enter coin if f7 >= 0.15% ; keep held coin while f7 >= 0.05% (hysteresis)
  weights    equal weight across held coins, total spot notional = 1 (perp short of equal notional);
             cash (0 return) when nothing qualifies
  execution  at the 01:00 UTC close (1h after signal), taker on both legs
  P&L        hourly: w * (r_spot - r_perp) + w * funding (short perp receives positive funding)
  integrity  entry requires |perp/spot - 1| < 25% (token identity); a leg that stops trading forces
             an exit at its last price (weight 0 until re-admitted at a weekly decision)
  costs      per side per leg: BTC/ETH spot 8 / perp 5.5 bp; others 15 / 15 bp (base);
             optimistic 0.5x, pessimistic 2x
Reported: annual return, Sharpe, max drawdown, worst week, invested fraction, funding vs basis legs.
Partition: discovery (2020-03..2022-12) | validation (2023-24) | holdout (2025-01..2026-10).
Reproduce: python -m research.experiments.E014_cash_and_carry discovery
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from src.data.store import DISCOVERY_END, HOLD, HOLDOUT_START, LOG, PROC
from src.statistics.plotstyle import INK2, SERIES, plt

ROOT = Path(__file__).resolve().parents[2]
ENTER, KEEP, TOP_N = 0.0015, 0.0005, 40
CHEAP = {"BTCUSDT": (8.0, 5.5), "ETHUSDT": (8.0, 5.5)}
DEFAULT_COST = (15.0, 15.0)


def load_matrices(include_holdout):
    sp, pp, fu, qv, first = {}, {}, {}, {}, {}
    for p in sorted(PROC.glob("um_*_1h.parquet")):
        s = p.name.split("_")[1]
        spath, fpath = PROC / f"spot_{s}_1h.parquet", PROC / f"um_{s}_funding.parquet"
        if not (spath.exists() and fpath.exists()):
            continue
        k, sk, f = pd.read_parquet(p), pd.read_parquet(spath), pd.read_parquet(fpath).funding_rate
        if include_holdout:
            for name, obj in ((p.name, "k"), (spath.name, "sk"), (fpath.name, "f")):
                h = HOLD / name
                if h.exists():
                    extra = pd.read_parquet(h)
                    if obj == "k":
                        k = pd.concat([k, extra])
                    elif obj == "sk":
                        sk = pd.concat([sk, extra])
                    else:
                        f = pd.concat([f, extra.funding_rate])
        c, sc = k.close.copy(), sk.close.copy()
        c.index, sc.index = c.index + pd.Timedelta(hours=1), sc.index + pd.Timedelta(hours=1)
        pp[s], sp[s], qv[s], first[s] = c, sc, k.quote_volume, k.index[0]
        f.index = f.index.floor("h")
        fu[s] = f.groupby(level=0).sum()
    return sp, pp, fu, qv, first


def run(partition="discovery", assets=None, enter=ENTER, keep=KEEP, tag=""):
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tall_um_spot_1h_funding\tC001-S final holdout test (registry)\n")
    sp, pp, fu, qv, first = load_matrices(ho)
    t0, t1 = {"discovery": (pd.Timestamp("2020-03-02", tz="UTC"), DISCOVERY_END),
              "validation": (DISCOVERY_END, HOLDOUT_START),
              "holdout": (HOLDOUT_START, pd.Timestamp("2026-11-01", tz="UTC"))}[partition]
    hours = pd.date_range(t0 - pd.Timedelta(days=40), t1, freq="1h", tz="UTC", inclusive="left")
    syms = sorted(sp)
    S = pd.DataFrame({s: sp[s].reindex(hours) for s in syms})
    P = pd.DataFrame({s: pp[s].reindex(hours) for s in syms})
    F = pd.DataFrame({s: fu[s].reindex(hours) for s in syms}).fillna(0.0)
    QV = pd.DataFrame({s: qv[s] for s in syms}).resample("1D").sum(min_count=1)
    QV.index = QV.index + pd.Timedelta(days=1)
    qv30 = QV.rolling(30, min_periods=20).mean()
    rS, rP = S.pct_change(fill_method=None), P.pct_change(fill_method=None)
    # weekly decisions on Mondays 00:00 (signal) -> effective from 01:00
    mondays = [d for d in pd.date_range(t0.floor("D"), t1, freq="W-MON", tz="UTC") if d >= t0]
    held = set()
    W = pd.DataFrame(0.0, index=hours, columns=syms)
    log = []
    f7_all = F.rolling(24 * 7, min_periods=24 * 7).sum()
    for i, d in enumerate(mondays):
        f7 = f7_all.loc[d] if d in f7_all.index else None
        if f7 is None:
            continue
        q = qv30.reindex([d]).iloc[0] if d in qv30.index else pd.Series(dtype=float)
        age_ok = pd.Series({s: (d - first[s]).days >= 30 for s in syms})
        same_token = ((P.loc[d] / S.loc[d] - 1).abs() < 0.25)  # identity check (e.g. LUNA spot relaunch)
        avail = S.loc[d].notna() & P.loc[d].notna() & age_ok & same_token
        elig = q[avail[q.index].fillna(False)].dropna()
        uni = set(elig.sort_values(ascending=False).index[:TOP_N])
        if assets:
            uni = {a for a in assets if a in elig.index}
        new = {s for s in uni if f7.get(s, 0) >= enter}
        keep_set = {s for s in held & uni if f7.get(s, 0) >= keep}
        held = new | keep_set
        start = d + pd.Timedelta(hours=1)
        end = mondays[i + 1] + pd.Timedelta(hours=1) if i + 1 < len(mondays) else t1
        if held:
            W.loc[(W.index >= start) & (W.index < end), sorted(held)] = 1.0 / len(held)
        log.append((d, len(held), float(np.mean([f7[s] for s in held])) if held else 0.0))
    # forced exit when either leg stops trading (delisting / halt): zero weight from the first
    # missing hour until the next weekly decision re-admits it
    gone = (S.isna() | P.isna())
    W = W.where(~gone, 0.0)
    W = W.loc[W.index >= t0]
    rS, rP, F = rS.loc[W.index].fillna(0.0), rP.loc[W.index].fillna(0.0), F.loc[W.index]
    Wh = W.shift(1).fillna(0.0)  # weight held over hour (t-1, t]
    basis_leg = (Wh * (rS - rP)).sum(axis=1)
    # funding settled at hour t is paid to positions held into t
    fund_leg = (Wh * F).sum(axis=1)
    dW = W.diff().abs().fillna(W.abs())
    res = {"partition": partition, "weeks": len(log), "avg_coins_held": float(np.mean([x[1] for x in log])),
           "frac_weeks_invested": float(np.mean([x[1] > 0 for x in log]))}
    for name, mult in (("opt", 0.5), ("base", 1.0), ("pess", 2.0)):
        cs = pd.Series({s: sum(CHEAP.get(s, DEFAULT_COST)) * mult for s in syms})  # spot+perp per side
        cost = (dW * cs).sum(axis=1) / 1e4
        net = basis_leg + fund_leg - cost
        wk = net.resample("W-MON").sum()
        eq = (1 + net).cumprod()
        res[name] = dict(net_ann=float(net.sum() / (len(net) / 8760)), funding_ann=float(fund_leg.sum() / (len(net) / 8760)),
                         basis_ann=float(basis_leg.sum() / (len(net) / 8760)), cost_ann=float(cost.sum() / (len(net) / 8760)),
                         sharpe=float(net.mean() / net.std() * np.sqrt(8760)) if net.std() > 0 else np.nan,
                         sharpe_weekly=float(wk.mean() / wk.std() * np.sqrt(52)),
                         maxdd=float((eq / eq.cummax() - 1).min()), worst_week=float(wk.min()),
                         worst_hour=float(net.min()), pct_weeks_negative=float((wk < 0).mean()))
        if name == "base":
            base_net, base_wk = net, wk
    res["by_year_base"] = {int(y): dict(ret=float(g.sum()), sharpe_w=float(base_wk[base_wk.index.year == y].mean() / base_wk[base_wk.index.year == y].std() * np.sqrt(52)))
                           for y, g in base_net.groupby(base_net.index.year)}
    # benchmark: BTC+ETH always-on carry (50/50), base costs, entered once
    Wb = pd.DataFrame(0.0, index=W.index, columns=syms)
    Wb[["BTCUSDT", "ETHUSDT"]] = 0.5
    Whb = Wb.shift(1).fillna(0.0)
    bnet = (Whb * (rS - rP)).sum(axis=1) + (Whb * F).sum(axis=1)
    res["bench_btc_eth_always"] = dict(net_ann=float(bnet.sum() / (len(bnet) / 8760)),
                                       sharpe=float(bnet.mean() / bnet.std() * np.sqrt(8760)))
    print(json.dumps(res, indent=1, default=float))
    fig, axs = plt.subplots(1, 2, figsize=(11, 3.5))
    axs[0].plot((1 + base_net).cumprod(), color=SERIES[0], label="carry book net (base)")
    axs[0].plot((1 + fund_leg).cumprod(), color=SERIES[2], lw=1, label="funding leg")
    axs[0].plot((1 + basis_leg).cumprod(), color=SERIES[1], lw=1, label="basis leg")
    axs[0].plot((1 + bnet).cumprod(), color=INK2, lw=1, ls="--", label="BTC+ETH always-on")
    axs[0].legend(fontsize=7)
    axs[0].set_title(f"E014 cash-and-carry — {partition}")
    lg = pd.DataFrame(log, columns=["d", "n", "f7"]).set_index("d")
    axs[1].bar(lg.index, lg.n, width=5, color=SERIES[0])
    axs[1].set_title("coins held per week")
    fig.tight_layout()
    fig.savefig(ROOT / f"figures/E014{tag}_carry_{partition}.png")
    (ROOT / f"research/experiments/E014{tag}_{partition}_results.json").write_text(json.dumps(res, indent=1, default=float))
    return res


if __name__ == "__main__":
    part = sys.argv[1] if len(sys.argv) > 1 else "discovery"
    variant = sys.argv[2] if len(sys.argv) > 2 else "alts"
    if variant == "alts":
        run(part)
    elif variant == "majors_always":
        run(part, assets=["BTCUSDT", "ETHUSDT"], enter=-1.0, keep=-1.0, tag="_majors_always")
    elif variant == "majors_filtered":   # C001-S primary: enter f7 >= 0.05%, exit f7 < 0
        run(part, assets=["BTCUSDT", "ETHUSDT"], enter=0.0005, keep=0.0, tag="_majors_filtered")
