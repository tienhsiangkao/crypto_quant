"""E054 — H041: coin-age factor, young coins underperform (spec: REGISTRY H041).

Reproduce: python -m research.experiments.E054_age_factor discovery|validation|holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E044_listing_drift import first_day
from research.experiments.E048_price_and_illiquidity import fm
from src.data.store import LOG
from src.data.xs_panel import build
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2019-07-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01"),
       "holdout": ("2025-01-01", "2026-10-01")}
COST = 0.0015


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_1h_all_universe\tH041 final holdout test (registry)\n")
    X = build(top_n=200, rank_min=1, symbols="all", include_holdout=ho, hold_only_symbols=ho)
    R, U = X["R"], X["U"]
    AB = R.sub(R.where(U).mean(axis=1), axis=0)
    first = {s: first_day("spot", s, ho) for s in R.columns}
    months = pd.date_range(lo, hi, freq="MS", tz="UTC")
    rows = []
    for d, nxt in zip(months[:-1], months[1:]):
        if nxt > AB.index[-1]:
            continue
        seg = AB.loc[(AB.index > d) & (AB.index <= nxt)]
        for t in U.columns[U.loc[d]]:
            if first.get(t) is None or seg[t].notna().mean() < 0.8:
                continue
            age = (d - first[t]).days
            rows.append(dict(month=d, ticker=t, ret=float(seg[t].sum()), logage=float(np.log(max(age, 1))), age=age))
    D = pd.DataFrame(rows)
    res = {"partition": partition, "months": int(D.month.nunique()), "coins_per_month": round(float(D.groupby("month").size().mean()), 1)}
    b = fm(D, ["logage"])["logage"]
    res["primary"] = dict(mean_pct=round(float(b.mean() * 100), 2), t=round(float(nw_tstat(b.values, 3)), 2), months=len(b))
    b2 = fm(D[D.age > 120], ["logage"])["logage"]
    res["older_than_120d"] = dict(mean_pct=round(float(b2.mean() * 100), 2), t=round(float(nw_tstat(b2.values, 3)), 2))
    qs, net, prev = [], [], None
    for m, g in D.groupby("month"):
        if len(g) < 20:
            continue
        q = g.logage.rank(pct=True)
        old, young = g[q > 0.8], g[q <= 0.2]
        sp = old.ret.mean() - young.ret.mean()
        w = {**{k: 1 / len(old) for k in old.ticker}, **{k: -1 / len(young) for k in young.ticker}}
        turn = sum(abs(w.get(k, 0) - (prev or {}).get(k, 0)) for k in set(w) | set(prev or {}))
        qs.append(sp)
        net.append(sp - COST * turn)
        prev = w
    qs, net = np.array(qs), np.array(net)
    res["quintile_old_minus_young"] = dict(mean_pct=round(float(qs.mean() * 100), 2), t=round(float(nw_tstat(qs, 3)), 2),
                                           net_mean_pct=round(float(net.mean() * 100), 2),
                                           net_sharpe=round(float(net.mean() / net.std(ddof=1) * np.sqrt(12)), 2))
    res["by_year_pct"] = {int(y): round(float(g.mean() * 100), 2) for y, g in b.groupby(b.index.year)}
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E054_{partition}_results.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
