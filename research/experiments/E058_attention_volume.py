"""E058 — H043: abnormal trading volume (attention spike) predicts next-month underperformance."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E044_listing_drift import first_day
from research.experiments.E048_price_and_illiquidity import daily_qv, fm
from src.data.store import LOG
from src.data.xs_panel import STABLE, build
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2019-07-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01"),
       "holdout": ("2025-01-01", "2026-10-01")}


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_1h_all_universe\tH043 final holdout test (registry)\n")
    X = build(top_n=200, rank_min=1, symbols="all", include_holdout=ho, hold_only_symbols=ho)
    R, U = X["R"], X["U"]
    AB = R.sub(R.where(U).mean(axis=1), axis=0)
    QV = daily_qv([c for c in R.columns if c not in STABLE], ho).reindex(R.index)
    v30 = QV.rolling(30, min_periods=20).mean()
    v180 = QV.shift(30).rolling(150, min_periods=100).mean()
    abv = np.log(v30 / v180)
    first = {s: first_day("spot", s, ho) for s in R.columns}
    months = pd.date_range(lo, hi, freq="MS", tz="UTC")
    rows = []
    for d, nxt in zip(months[:-1], months[1:]):
        if nxt > AB.index[-1]:
            continue
        seg = AB.loc[(AB.index > d) & (AB.index <= nxt)]
        r1 = AB.loc[(AB.index > d - pd.Timedelta(days=30)) & (AB.index <= d)].sum(min_count=20)
        for t in U.columns[U.loc[d]]:
            x = abv.at[d, t] if t in abv.columns else np.nan
            if not np.isfinite(x) or first.get(t) is None or seg[t].notna().mean() < 0.8 or not np.isfinite(r1[t]):
                continue
            rows.append(dict(month=d, ret=float(seg[t].sum()), abvol=float(x), r1=float(r1[t]),
                             logage=float(np.log(max((d - first[t]).days, 1)))))
    D = pd.DataFrame(rows)
    res = {"partition": partition, "months": int(D.month.nunique()), "coins_per_month": round(float(D.groupby("month").size().mean()), 1)}
    for nm, cols in (("primary", ["abvol"]), ("controlled", ["abvol", "logage", "r1"])):
        b = fm(D, cols)
        res[nm] = {c: dict(mean_pct=round(float(b[c].mean() * 100), 2), t=round(float(nw_tstat(b[c].values, 3)), 2)) for c in cols}
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E058_{partition}_results.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
