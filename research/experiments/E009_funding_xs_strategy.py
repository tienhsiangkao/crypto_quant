"""E009 — Cross-sectional funding strategy (short crowded longs / long crowded shorts).

Spec (fixed before looking at P&L):
  universe   point-in-time top-40 USD-M perps by trailing-30d volume, age >= 30d
  signal     rank-centred f24 (funding settled in the last 24h, through 00:00 UTC)
  target     w_i = -rank_c(f24_i) / sum|rank_c|   (dollar-neutral, gross exposure 1)
  holding    staggered 3-day: book_t = mean(target_t, target_{t-1}, target_{t-2})
  execution  at the 01:00 UTC price (1h after signal), taker
  P&L        price return 01:00 -> 01:00 next day + funding settlements (short receives f>0)
  costs      8 / 15 / 30 bp per side (optimistic / base / pessimistic), on |Δw|
Diagnostics: by year, winsorized returns (1%/99% per day), with/without the price or funding leg,
random-permutation null (shuffle f24 across coins within each day; preserves everything else).
Partition: discovery | validation | holdout.  Reproduce: python -m research.experiments.E009_funding_xs_strategy discovery
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from src.data.store import DISCOVERY_END, HOLD, HOLDOUT_START, LOG, PROC
from src.statistics.plotstyle import INK2, SERIES, plt

ROOT = Path(__file__).resolve().parents[2]
COSTS = {"opt": 8.0, "base": 15.0, "pess": 30.0}
TOP_N, MIN_AGE, STAGGER = 40, 30, 3


def load_hourly(include_holdout, symbols="original"):
    from src.data.xs_panel import ORIGINAL
    px, qv, fu, first = {}, {}, {}, {}
    for p in sorted(PROC.glob("um_*_1h.parquet")):
        s = p.name.split("_")[1]
        if symbols == "original" and s not in ORIGINAL:
            continue
        k = pd.read_parquet(p)
        fpath = PROC / f"um_{s}_funding.parquet"
        if not fpath.exists():
            continue
        f = pd.read_parquet(fpath).funding_rate
        if include_holdout and (HOLD / p.name).exists():
            k = pd.concat([k, pd.read_parquet(HOLD / p.name)])
            hf = HOLD / f"um_{s}_funding.parquet"
            if hf.exists():
                f = pd.concat([f, pd.read_parquet(hf).funding_rate])
        c = k.close.copy()
        c.index = c.index + pd.Timedelta(hours=1)  # price at the bar's close time
        px[s], qv[s], first[s] = c, k.quote_volume, k.index[0]
        f.index = f.index.floor("h")
        fu[s] = f.groupby(level=0).sum()
    return px, qv, fu, first


def run(partition="discovery", n_perm=200, variant="top40", gate=False):
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tall_um_1h_and_funding\tH004-S1 final holdout test (registry)\n")
    px, qv, fu, first = load_hourly(ho, "original" if variant == "top40" else "all")
    days = pd.date_range("2020-01-01", "2026-11-01" if ho else "2025-01-01", freq="1D", tz="UTC")
    syms = sorted(px)
    P0 = pd.DataFrame({s: px[s].reindex(days) for s in syms})                         # 00:00 price
    P1 = pd.DataFrame({s: px[s].reindex(days + pd.Timedelta(hours=1)).values for s in syms}, index=days)  # 01:00 exec
    F = pd.DataFrame({s: fu[s] for s in syms})
    Fd = F.groupby(F.index.ceil("1D")).sum().reindex(days)          # settlements in (d-1, d]
    f24 = Fd.where(P0.notna())
    QV = pd.DataFrame({s: qv[s].resample("1D").sum(min_count=1) for s in syms})
    QV.index = QV.index + pd.Timedelta(days=1)
    qv30 = QV.rolling(30, min_periods=20).mean().reindex(days)
    age = pd.DataFrame({s: (days - first[s]).days for s in syms}, index=days)
    elig = (age >= MIN_AGE) & qv30.notna() & f24.notna() & P1.notna() & (qv30 > 0)
    vr = qv30.where(elig).rank(axis=1, ascending=False)
    inU = elig & (vr <= TOP_N) if variant == "top40" else elig & (vr <= 150) & (vr >= 41)
    # funding earned by a position held from 01:00 d to 01:00 d+1 = settlements at 08:00, 16:00 d and 00:00 d+1
    fund_next = Fd.shift(-1).fillna(0.0)
    ret_next = (P1.shift(-1) / P1 - 1)

    def target(sig):
        rc = sig.where(inU).rank(axis=1, pct=True).sub(0.5)
        rc = rc.sub(rc.mean(axis=1), axis=0)
        w = -rc.div(rc.abs().sum(axis=1), axis=0)
        if gate:  # H021: trade only on leverage-regime ON days
            from research.experiments.E034_dormancy import regime
            on = (regime(include_holdout=ho) >= 0.15).astype(float).reindex(w.index).fillna(0.0)
            w = w.mul(on, axis=0)
        return w.fillna(0.0)

    def book(sig):
        t = target(sig)
        return sum(t.shift(k).fillna(0.0) for k in range(STAGGER)) / STAGGER

    def pnl(w, cost):
        r = ret_next.fillna(0.0)
        # winsorize per-day cross-sectional returns for the diagnostic variant later
        price = (w * r).sum(axis=1)
        fund = -(w * fund_next).sum(axis=1)  # short (w<0) receives positive funding
        to = w.diff().abs().sum(axis=1).fillna(w.abs().sum(axis=1))
        return pd.DataFrame({"price": price, "funding": fund, "cost": to * cost / 1e4, "turnover": to})

    t0, t1 = {"discovery": ("2020-03-01", DISCOVERY_END), "validation": (DISCOVERY_END, HOLDOUT_START),
              "holdout": (HOLDOUT_START, pd.Timestamp("2026-10-30", tz="UTC"))}[partition]
    sl = slice(pd.Timestamp(t0, tz="UTC") if isinstance(t0, str) else t0, t1 - pd.Timedelta(days=1))
    W = book(f24)
    import os as _os
    if _os.environ.get("DUMP_BOOK"):  # optional: save daily target books for paper-signal equivalence checks
        W.to_parquet(ROOT / f"data/paper/research_book_{Path(__file__).stem}_{partition}.parquet")
    res = {"partition": partition, "avg_n": float(inU.loc[sl].sum(axis=1).mean())}
    for ck, c in COSTS.items():
        d = pnl(W, c).loc[sl]
        net = d.price + d.funding - d.cost
        res[ck] = dict(net_ann=float(net.mean() * 365), net_sr=float(net.mean() / net.std() * np.sqrt(365)),
                       price_ann=float(d.price.mean() * 365), funding_ann=float(d.funding.mean() * 365),
                       cost_ann=float(d.cost.mean() * 365), turnover_ann=float(d.turnover.mean() * 365),
                       gross_sr=float((d.price + d.funding).mean() / (d.price + d.funding).std() * np.sqrt(365)),
                       maxdd=float(((1 + net).cumprod() / (1 + net).cumprod().cummax() - 1).min()))
    base = pnl(W, COSTS["base"]).loc[sl]
    net = base.price + base.funding - base.cost
    res["by_year_net_sr"] = {int(y): float(g.mean() / g.std() * np.sqrt(365)) for y, g in net.groupby(net.index.year)}
    res["by_year_price_ann"] = {int(y): float(g.mean() * 365) for y, g in base.price.groupby(base.index.year)}
    # winsorized-return variant (diagnostic)
    r = ret_next.where(inU)
    lo, hi = r.quantile(0.01, axis=1), r.quantile(0.99, axis=1)
    rw = r.clip(lo, hi, axis=0).fillna(0.0)
    res["winsorized_price_ann"] = float((W * rw).sum(axis=1).loc[sl].mean() * 365)
    # BTC/ETH excluded variant
    f_ex = f24.drop(columns=[c for c in ("BTCUSDT", "ETHUSDT") if c in f24])
    # permutation null: shuffle f24 across universe members each day
    rng = np.random.default_rng(5)
    null = []
    fv = f24.where(inU).values
    for _ in range(n_perm):
        sh = fv.copy()
        for i in range(sh.shape[0]):
            m = np.isfinite(sh[i])
            sh[i, m] = rng.permutation(sh[i, m])
        dd = pnl(book(pd.DataFrame(sh, index=days, columns=syms)), COSTS["base"]).loc[sl]
        nn = dd.price + dd.funding - dd.cost
        null.append(nn.mean() / nn.std() * np.sqrt(365))
    null = np.array(null)
    res["perm_null_sr_q"] = np.quantile(null, [0.05, 0.5, 0.95]).tolist()
    res["p_perm"] = float((1 + (null >= res["base"]["net_sr"]).sum()) / (n_perm + 1))
    print(json.dumps(res, default=float), flush=True)
    fig, ax = plt.subplots(1, 1, figsize=(8, 3.4))
    ax.plot((1 + net).cumprod(), color=SERIES[0], label="net (base costs)")
    ax.plot((1 + base.price).cumprod(), color=SERIES[1], lw=1, label="price leg")
    ax.plot((1 + base.funding).cumprod(), color=SERIES[2], lw=1, label="funding leg")
    ax.axhline(1, color=INK2, lw=0.8)
    ax.set_yscale("log")
    ax.set_title(f"E009 cross-sectional funding book — {partition}")
    ax.legend(fontsize=7)
    fig.savefig(ROOT / f"figures/E009{"" if variant == "top40" else "_" + variant}{"_gated" if gate else ""}_funding_xs_{partition}.png")
    (ROOT / f"research/experiments/E009{"" if variant == "top40" else "_" + variant}{"_gated" if gate else ""}_{partition}_results.json").write_text(json.dumps(res, indent=1, default=float))
    return res


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery", variant=sys.argv[2] if len(sys.argv) > 2 else "top40", gate=len(sys.argv) > 3 and sys.argv[3] == "gated")
