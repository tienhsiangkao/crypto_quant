"""E070 — H052: long-only composite tilt vs the market, and inverse-volatility long-short, in simple returns.

Reproduce: python -m research.experiments.E070_tail_robust_composite discovery|validation
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E069_simple_return_books import WIN, rows_for
from src.data.xs_panel import build
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
COST = 0.0015


def turnover(w, prev):
    return sum(abs(w.get(k, 0) - prev.get(k, 0)) for k in set(w) | set(prev))


def summ(x):
    x = np.asarray(x)
    return dict(mean_pct=round(float(x.mean() * 100), 2), t=round(float(nw_tstat(x, 3)), 2),
                sharpe=round(float(x.mean() / x.std(ddof=1) * np.sqrt(12)), 2), worst_pct=round(float(x.min() * 100), 1),
                median_pct=round(float(np.median(x) * 100), 2), months=len(x))


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    res = {"partition": partition}
    for uni, n in (("top200", 200), ("top50", 50)):
        X = build(top_n=n, rank_min=1, symbols="all")
        D = rows_for(X, lo, hi)
        R = X["R"]
        sig = {}
        for d in D.month.unique():
            past = R.loc[(R.index > d - pd.Timedelta(days=30)) & (R.index <= d)]
            sig[d] = past.std()
        D["vol"] = [sig[m].get(t, np.nan) for m, t in zip(D.month, D.ticker)]
        tilt, low, ivw, eqw, mk = [], [], [], [], []
        pl, pi = {}, {}
        for m, g in D.groupby("month"):
            if len(g) < 20:
                continue
            q = g.comp.rank(pct=True)
            L, S = g[q > 0.8], g[q <= 0.2]
            wl = {k: 1 / len(L) for k in L.ticker}
            tilt.append(L.simple.mean() - g.simple.mean() - COST * turnover(wl, pl))
            pl = wl
            low.append(S.simple.mean() - g.simple.mean())
            mk.append(g.simple.mean())
            il, is_ = 1 / L.vol, 1 / S.vol
            il, is_ = il / il.sum(), is_ / is_.sum()
            w = {**dict(zip(L.ticker, il)), **{k: -v for k, v in zip(S.ticker, is_)}}
            ivw.append(float((il * L.simple).sum() - (is_ * S.simple).sum()) - COST * turnover(w, pi))
            pi = w
        res[uni] = {"long_only_tilt_net": summ(tilt), "short_leg_minus_universe": summ(low),
                    "invvol_long_short_net": summ(ivw), "universe_ew_mean_pct": round(float(np.mean(mk) * 100), 2)}
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E070_{partition}_results.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
