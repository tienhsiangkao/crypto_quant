"""E057 — H041c: age factor controlling for size (volume) and past returns. discovery|validation only."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E044_listing_drift import first_day
from research.experiments.E048_price_and_illiquidity import fm
from src.data.xs_panel import build
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2019-07-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01")}


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    X = build(top_n=200, rank_min=1, symbols="all")
    R, U, qv30 = X["R"], X["U"], X["qv30"]
    AB = R.sub(R.where(U).mean(axis=1), axis=0)
    first = {s: first_day("spot", s, False) for s in R.columns}
    months = pd.date_range(lo, hi, freq="MS", tz="UTC")
    rows = []
    for d, nxt in zip(months[:-1], months[1:]):
        seg = AB.loc[(AB.index > d) & (AB.index <= nxt)]
        r1 = AB.loc[(AB.index > d - pd.Timedelta(days=30)) & (AB.index <= d)].sum(min_count=20)
        r6 = AB.loc[(AB.index > d - pd.Timedelta(days=210)) & (AB.index <= d - pd.Timedelta(days=30))].sum(min_count=120)
        for t in U.columns[U.loc[d]]:
            if first.get(t) is None or seg[t].notna().mean() < 0.8 or not np.isfinite(r1[t]) or not np.isfinite(r6[t]):
                continue
            rows.append(dict(month=d, ret=float(seg[t].sum()), logage=float(np.log(max((d - first[t]).days, 1))),
                             size=float(qv30.at[d, t]), r1=float(r1[t]), r6=float(r6[t])))
    D = pd.DataFrame(rows)
    res = {"partition": partition, "months": int(D.month.nunique()), "coins_per_month": round(float(D.groupby("month").size().mean()), 1)}
    for nm, cols in (("age_alone", ["logage"]), ("full", ["logage", "size", "r1", "r6"])):
        b = fm(D, cols)
        res[nm] = {c: dict(mean_pct=round(float(b[c].mean() * 100), 2), t=round(float(nw_tstat(b[c].values, 3)), 2)) for c in cols}
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E057_{partition}_results.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
