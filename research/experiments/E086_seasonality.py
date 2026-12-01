"""E086 — H068: same-calendar-month return seasonality in the cross-section (spec: REGISTRY H068).

Reproduce: python -m research.experiments.E086_seasonality discovery|validation|holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E048_price_and_illiquidity import fm
from src.data.store import LOG
from src.data.xs_panel import build
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2019-07-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01"), "holdout": ("2025-01-01", "2026-11-01")}
COST = 0.0015


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_1h top-200 panel\tH068 final holdout test (registry)\n")
    X = build(top_n=200, rank_min=1, symbols="all", include_holdout=ho, hold_only_symbols=ho)
    R, U = X["R"], X["U"]
    # monthly log returns of every coin (month m = days in (start of m, start of m+1]); excess over the EW top-200 at month start
    starts = pd.date_range(R.index[0].ceil("1D") + pd.offsets.MonthBegin(0), R.index[-1], freq="MS", tz="UTC")
    MR, MX, SIMPLE = {}, {}, {}
    for d, n in zip(starts[:-1], starts[1:]):
        seg = R.loc[(R.index > d) & (R.index <= n)]
        cov = seg.notna().mean()
        mr = seg.sum().where(cov >= 0.8)
        MR[d] = mr
        if d in U.index and U.loc[d].any():
            mkt = mr[U.columns[U.loc[d]]].mean()
            MX[d] = mr - mkt
        else:
            MX[d] = mr - mr.mean()
        SIMPLE[d] = np.expm1(mr)
    MX = pd.DataFrame(MX).T
    SIMPLE = pd.DataFrame(SIMPLE).T
    rows = []
    for d in MX.index:
        if not (lo <= d < hi) or d not in U.index:
            continue
        lags = [d - pd.DateOffset(months=12 * k) for k in (1, 2, 3)]
        lags = [x for x in lags if x in MX.index]
        nons = [d - pd.DateOffset(months=k) for k in range(1, 12)]
        nons = [x for x in nons if x in MX.index]
        for t in U.columns[U.loc[d]]:
            if not np.isfinite(MX.at[d, t]):
                continue
            s = MX.loc[lags, t].dropna() if lags else pd.Series(dtype=float)
            if len(s) == 0:
                continue
            rows.append(dict(month=d, ticker=t, ret=float(MX.at[d, t]), simple=float(SIMPLE.at[d, t]), S=float(s.mean()),
                             S12=float(MX.at[lags[0], t]) if lags and np.isfinite(MX.at[lags[0], t]) else np.nan,
                             NS=float(MX.loc[nons, t].mean()) if nons else np.nan, nlag=len(s)))
    D = pd.DataFrame(rows)
    res = {"partition": partition, "months": int(D.month.nunique()), "coins_per_month": round(float(D.groupby("month").size().mean()), 1),
           "mean_lags_available": round(float(D.nlag.mean()), 2)}
    b = fm(D, ["S"])
    res["primary"] = dict(mean_pct=round(float(b.S.mean() * 100), 2), t=round(float(nw_tstat(b.S.values, 3)), 2))
    res["by_year_pct"] = {int(y): round(float(g.mean() * 100), 2) for y, g in b.S.groupby(b.index.year)}
    for c in ("S12", "NS"):
        bb = fm(D.dropna(subset=[c]), [c])
        res[c] = dict(mean_pct=round(float(bb[c].mean() * 100), 2), t=round(float(nw_tstat(bb[c].values, 3)), 2))
    bj = fm(D.dropna(subset=["NS"]), ["S", "NS"])
    res["joint_S_NS"] = {c: dict(mean_pct=round(float(bj[c].mean() * 100), 2), t=round(float(nw_tstat(bj[c].values, 3)), 2)) for c in bj.columns}
    net, prev = [], None
    for _, g in D.groupby("month"):
        if len(g) < 20:
            continue
        q = g.S.rank(pct=True)
        L, S_ = g[q > 0.8], g[q <= 0.2]
        w = {**{k: 1 / len(L) for k in L.ticker}, **{k: -1 / len(S_) for k in S_.ticker}}
        turn = sum(abs(w.get(k, 0) - (prev or {}).get(k, 0)) for k in set(w) | set(prev or {}))
        net.append(L.simple.mean() - S_.simple.mean() - COST * turn)
        prev = w
    net = np.array(net)
    res["book_simple"] = dict(months=len(net), net_pct=round(float(net.mean() * 100), 2), t=round(float(nw_tstat(net, 3)), 2),
                              sharpe=round(float(net.mean() / net.std(ddof=1) * np.sqrt(12)), 2), worst_pct=round(float(net.min() * 100), 1))
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E086_{partition}_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
