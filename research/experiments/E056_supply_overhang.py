"""E056 — H042: supply overhang (share of documented supply not yet unlocked) and the age effect.

Reproduce: python -m research.experiments.E056_supply_overhang discovery|validation|holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E041_inflation_factor import supply
from research.experiments.E044_listing_drift import first_day
from research.experiments.E048_price_and_illiquidity import fm
from src.data.store import LOG
from src.data.xs_panel import build
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2020-07-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01"),
       "holdout": ("2025-01-01", "2026-10-01")}


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_1h_all_universe\tH042 final holdout test (registry)\n")
    S = supply()
    X = build(top_n=200, rank_min=1, symbols="all", include_holdout=ho, hold_only_symbols=ho)
    R, U = X["R"], X["U"]
    AB = R.sub(R.where(U).mean(axis=1), axis=0)
    months = pd.date_range(lo, hi, freq="MS", tz="UTC")
    rows = []
    for d, nxt in zip(months[:-1], months[1:]):
        if nxt > AB.index[-1]:
            continue
        seg = AB.loc[(AB.index > d) & (AB.index <= nxt)]
        for t in U.columns[U.loc[d]]:
            if t not in S or seg[t].notna().mean() < 0.8:
                continue
            tot = S[t]["total"]
            if tot.index[0] > d or not tot.iloc[-1] > 0:
                continue
            f0 = first_day("spot", t, ho)
            if f0 is None:
                continue
            rows.append(dict(month=d, ret=float(seg[t].sum()), overhang=1 - float(tot.asof(d)) / float(tot.iloc[-1]),
                             logage=float(np.log(max((d - f0).days, 1)))))
    D = pd.DataFrame(rows)
    D = D[D.groupby("month").month.transform("size") >= 15]
    res = {"partition": partition, "months": int(D.month.nunique()), "coins_per_month": round(float(D.groupby("month").size().mean()), 1),
           "mean_overhang": round(float(D.overhang.mean()), 3),
           "corr_overhang_age": round(float(D.groupby("month").apply(lambda g: g.overhang.corr(g.logage)).mean()), 3)}
    for nm, cols in (("primary_overhang", ["overhang"]), ("age_mapped", ["logage"]), ("joint", ["overhang", "logage"])):
        b = fm(D.assign(ret=D.ret), cols)
        res[nm] = {c: dict(mean_pct=round(float(b[c].mean() * 100), 2), t=round(float(nw_tstat(b[c].values, 3)), 2)) for c in cols}
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E056_{partition}_results.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
