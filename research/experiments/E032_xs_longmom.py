"""E032 — H018: cross-sectional 3-12-month momentum (monthly, non-overlapping), top-100 coins.

Spec = REGISTRY H018 (commit cfd970e). Signal at month start d: mean rank of log returns over
(d-L-7, d-7], L in {90,180,365}. Target: log return d+1 -> d+31 (entry next day), cross-sectionally
demeaned (primary) and BTC-beta residual (secondary). FM slope per month on rank-centred signal;
NW t (lag 1). Economic: top-minus-bottom quintile, equal weight, net of 15 bp/side (ranks 1-50) and
30 bp/side (51-100) on entry and exit.
Reproduce: python -m research.experiments.E032_xs_longmom discovery
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from src.data.store import DISCOVERY_END, HOLDOUT_START
from src.data.xs_panel import build
from src.statistics.core import nw_se_mean

ROOT = Path(__file__).resolve().parents[2]
LS = (90, 180, 365)


def run(partition="discovery"):
    ho = partition == "holdout"
    if ho:
        from src.data.store import LOG
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_1h_all_universe\tH018/H018-S final holdout test (registry)\n")
    X = build(top_n=100, rank_min=1, symbols="all", include_holdout=ho)
    P, R, U, beta, qv30 = X["P"], X["R"], X["U"], X["beta"], X["qv30"]
    lp = np.log(P)
    hist_ok = R.rolling(372, min_periods=340).count() >= 340
    ranks = [((lp.shift(7) - lp.shift(7 + L)).where(U & hist_ok)).rank(axis=1, pct=True) for L in LS]
    S = sum(ranks) / len(ranks)
    vrank = qv30.where(U).rank(axis=1, ascending=False)
    lo, hi = {"discovery": (pd.Timestamp("2019-01-01", tz="UTC"), DISCOVERY_END),
              "validation": (DISCOVERY_END, HOLDOUT_START),
              "holdout": (HOLDOUT_START, pd.Timestamp("2026-11-01", tz="UTC"))}[partition]
    rows = []
    for d in [d for d in P.index if d.day == 1 and lo <= d and d + pd.Timedelta(days=31) < hi]:
        s = S.loc[d].dropna()
        s = s[s.index != "BTCUSDT"]
        if len(s) < 20:
            continue
        e, x = d + pd.Timedelta(days=1), d + pd.Timedelta(days=31)
        fwd = (lp.loc[x] - lp.loc[e])[s.index]
        btc = lp.loc[x, "BTCUSDT"] - lp.loc[e, "BTCUSDT"]
        ok = fwd.notna()
        s, fwd = s[ok], fwd[ok]
        res_fwd = fwd - beta.loc[d, s.index].fillna(1.0) * btc
        xc = s.rank(pct=True) - 0.5
        slope = float((xc * (fwd - fwd.mean())).sum() / (xc ** 2).sum())
        slope_res = float((xc * (res_fwd - res_fwd.mean())).sum() / (xc ** 2).sum())
        q = pd.qcut(s.rank(method="first"), 5, labels=False)
        cost = np.where(vrank.loc[d, s.index] <= 50, 15.0, 30.0) / 1e4
        net = np.expm1(fwd) - 2 * cost
        spread = float(net[q == 4].mean() - net[q == 0].mean())
        rows.append(dict(d=d, n=len(s), slope=slope, slope_res=slope_res, spread_net=spread,
                         top=float(np.expm1(fwd[q == 4]).mean()), bottom=float(np.expm1(fwd[q == 0]).mean())))
    D = pd.DataFrame(rows).set_index("d")
    out = {"partition": partition, "n_months": len(D), "avg_n": round(float(D.n.mean()), 1)}
    for c in ("slope", "slope_res", "spread_net"):
        out[c] = dict(mean=round(float(D[c].mean()), 4), t=round(float(D[c].mean() / nw_se_mean(D[c].values, 1)), 2),
                      frac_pos=round(float((D[c] > 0).mean()), 3))
    out["spread_ann_sharpe"] = round(float(D.spread_net.mean() / D.spread_net.std() * np.sqrt(12)), 3)
    out["top_quintile_mean_month"] = round(float(D.top.mean()), 4)
    out["bottom_quintile_mean_month"] = round(float(D.bottom.mean()), 4)
    out["by_year_slope"] = {int(y): round(float(g.slope.mean()), 4) for y, g in D.groupby(D.index.year)}
    print(json.dumps(out, indent=1))
    D.to_csv(ROOT / f"research/experiments/E032_{partition}_months.csv")
    (ROOT / f"research/experiments/E032_{partition}_results.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
