"""E064 — H048: idiosyncratic volatility (lottery) effect and its relation to the age effect."""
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


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_1h_all_universe\tH048 final holdout test (registry)\n")
    X = build(top_n=200, rank_min=1, symbols="all", include_holdout=ho, hold_only_symbols=ho)
    R, U = X["R"], X["U"]
    mkt = R.where(U).mean(axis=1)
    AB = R.sub(mkt, axis=0)
    first = {s: first_day("spot", s, ho) for s in R.columns}
    months = pd.date_range(lo, hi, freq="MS", tz="UTC")
    rows = []
    for d, nxt in zip(months[:-1], months[1:]):
        if nxt > AB.index[-1]:
            continue
        seg = AB.loc[(AB.index > d) & (AB.index <= nxt)]
        past = R.loc[(R.index > d - pd.Timedelta(days=30)) & (R.index <= d)]
        m = mkt.loc[past.index]
        for t in U.columns[U.loc[d]]:
            y = past[t]
            ok = y.notna() & m.notna()
            if ok.sum() < 20 or first.get(t) is None or seg[t].notna().mean() < 0.8:
                continue
            b = np.polyfit(m[ok], y[ok], 1)
            resid = y[ok] - np.polyval(b, m[ok])
            rows.append(dict(month=d, ret=float(seg[t].sum()), ivol=float(resid.std()), mx=float(y.max()),
                             logage=float(np.log(max((d - first[t]).days, 1)))))
    D = pd.DataFrame(rows)
    res = {"partition": partition, "months": int(D.month.nunique()),
           "corr_ivol_age": round(float(D.groupby("month").apply(lambda g: g.ivol.corr(g.logage)).mean()), 3)}
    for nm, cols in (("primary_ivol", ["ivol"]), ("joint_ivol_age", ["ivol", "logage"]), ("max", ["mx"]), ("joint_max_age", ["mx", "logage"])):
        b = fm(D, cols)
        res[nm] = {c: dict(mean_pct=round(float(b[c].mean() * 100), 2), t=round(float(nw_tstat(b[c].values, 3)), 2)) for c in cols}
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E064_{partition}_results.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
