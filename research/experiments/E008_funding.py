"""E008 — Does perp funding (crowded positioning) predict returns? DISCOVERY 2020-02..2022-12.

(a) Cross-section, Fama-MacBeth: demeaned fwd return (h=1,3,7d) on rank(f24) and rank(r_past7),
    point-in-time top-40-by-volume universe; NW t over days (lag 2h).
(b) Quintile portfolios on f24: price return vs funding component of a short-high/long-low spread.
(c) Time series BTC/ETH: fwd return by f24 tercile (expanding-window terciles, no look-ahead).
Reproduce: python -m research.experiments.E008_funding
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.data.panel import build_panel, universe
from src.data.store import DISCOVERY_END, HOLDOUT_START
from src.statistics.core import nw_se_mean
from src.statistics.plotstyle import INK2, SERIES, plt

ROOT = Path(__file__).resolve().parents[2]
HS = (1, 3, 7)


def rank_c(x):
    return x.rank(pct=True) - 0.5


def fama_macbeth(U, h, cols):
    out = []
    for d, g in U.groupby("date"):
        g = g.dropna(subset=[f"r_fwd_{h}"] + cols)
        if len(g) < 15:
            continue
        y = g[f"r_fwd_{h}"] - g[f"r_fwd_{h}"].mean()
        X = np.column_stack([np.ones(len(g))] + [rank_c(g[c]).values for c in cols])
        b = np.linalg.lstsq(X, y.values, rcond=None)[0]
        out.append([d] + list(b[1:]))
    B = pd.DataFrame(out, columns=["date"] + cols).set_index("date")
    return {c: dict(mean_bp=1e4 * B[c].mean(), t=float(B[c].mean() / nw_se_mean(B[c].values, 2 * h)), n_days=len(B)) for c in cols}, B


def main(partition="discovery", variant="top40"):
    ho = partition == "holdout"
    if ho:
        from src.data.store import LOG
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tall_um_1h_and_funding\tH004 final holdout test (registry)\n")
    P = build_panel(include_holdout=ho, symbols="original" if variant == "top40" else "all")
    lo, hi = {"discovery": ("2020-02-01", DISCOVERY_END), "validation": (DISCOVERY_END, HOLDOUT_START),
              "holdout": (HOLDOUT_START, pd.Timestamp("2026-11-01", tz="UTC"))}[partition]
    lo = pd.Timestamp(lo, tz="UTC") if isinstance(lo, str) else lo
    P = P[(P.date >= lo) & (P.date < hi)]
    U = universe(P) if variant == "top40" else universe(P, top_n=150, rank_min=41)
    if variant != "top40":  # same >= 15 members/day rule as the Fama-MacBeth step
        U = U[U.groupby("date").symbol.transform("size") >= 15]
    res = {"n_days": int(U.date.nunique()), "avg_universe": float(U.groupby("date").size().mean()), "fm": {}, "quintiles": {}, "ts": {}}
    for h in HS:
        r1, _ = fama_macbeth(U, h, ["f24"])
        r2, _ = fama_macbeth(U, h, ["f24", "r_past7"])
        res["fm"][h] = {"f24_only": r1, "f24_plus_past7": r2}
        print(h, json.dumps(res["fm"][h]), flush=True)
    # quintiles on f24 (h=1 day, daily rebalanced, equal weight)
    U = U.copy()
    U["q"] = U.groupby("date").f24.transform(lambda x: pd.qcut(x.rank(method="first"), 5, labels=False))
    for h in HS:
        q = U.groupby(["date", "q"]).agg(r=(f"r_fwd_{h}", "mean"), fu=(f"fund_fwd_{h}", "mean"), f24=("f24", "mean")).reset_index()
        piv = q.pivot(index="date", columns="q")
        # short Q4 (highest funding), long Q0: price leg = r0 - r4 ; funding leg = fu4 - fu0 (short receives)
        price = (piv["r"][0] - piv["r"][4]).dropna()
        fund = (piv["fu"][4] - piv["fu"][0]).dropna()
        res["quintiles"][h] = dict(mean_r_by_q_bp=(1e4 * piv["r"].mean()).round(1).tolist(),
                                   mean_f24_by_q_bp=(1e4 * piv["f24"].mean()).round(2).tolist(),
                                   spread_price_bp=1e4 * price.mean(), spread_price_t=float(price.mean() / nw_se_mean(price.values, 2 * h)),
                                   spread_funding_bp=1e4 * fund.mean())
        print("Q", h, json.dumps(res["quintiles"][h]), flush=True)
    # time series BTC / ETH
    for s in ["BTCUSDT", "ETHUSDT"]:
        d = P[P.symbol == s].set_index("date").sort_index()
        # expanding terciles of f24 using only past values
        lo = d.f24.expanding(60).quantile(1 / 3).shift(1)
        hi = d.f24.expanding(60).quantile(2 / 3).shift(1)
        d["terc"] = np.where(d.f24 <= lo, 0, np.where(d.f24 >= hi, 2, 1))
        d.loc[lo.isna(), "terc"] = np.nan
        ts = {}
        for h in HS:
            g = d.dropna(subset=["terc", f"r_fwd_{h}"]).groupby("terc")[f"r_fwd_{h}"]
            ts[h] = {int(k): dict(mean_bp=1e4 * v.mean(), se_bp=1e4 * nw_se_mean(v.values, 2 * h), n=len(v)) for k, v in g}
        res["ts"][s] = ts
        print(s, json.dumps({h: {k: round(v["mean_bp"], 1) for k, v in t.items()} for h, t in ts.items()}))
    # figure: quintile mean fwd returns (price) and funding, h = 3
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.5))
    qq = res["quintiles"]
    for i, h in enumerate(HS):
        axs[0].plot(range(5), qq[h]["mean_r_by_q_bp"], marker="o", color=SERIES[i], label=f"h = {h}d")
    axs[0].axhline(0, color=INK2, lw=0.8)
    axs[0].set_xticks(range(5))
    axs[0].set_xticklabels(["Q1 low f", "Q2", "Q3", "Q4", "Q5 high f"])
    axs[0].set_title("mean fwd perp price return by funding quintile (bp)")
    axs[0].legend()
    axs[1].bar(range(5), qq[1]["mean_f24_by_q_bp"], color=SERIES[0])
    axs[1].set_xticks(range(5))
    axs[1].set_xticklabels(["Q1", "Q2", "Q3", "Q4", "Q5"])
    axs[1].set_title("mean trailing-24h funding by quintile (bp)")
    fig.tight_layout()
    fig.savefig(ROOT / f"figures/E008{"" if variant == "top40" else "_" + variant}_funding_quintiles_{partition}.png")
    (ROOT / f"research/experiments/E008{"" if variant == "top40" else "_" + variant}_{partition}_results.json").write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    import sys
    main(sys.argv[1] if len(sys.argv) > 1 else "discovery", sys.argv[2] if len(sys.argv) > 2 else "top40")
