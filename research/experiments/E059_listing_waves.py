"""E059 — H044: listing waves (new Binance spot listings in the prior 90 days, detrended) predict alt-vs-BTC returns."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

import src  # noqa: F401
from research.experiments.E044_listing_drift import UNIV, first_day
from src.data.store import LOG
from src.data.xs_panel import build

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2020-04-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01"),
       "holdout": ("2025-01-01", "2026-10-01")}


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_1h_all_universe (first dates, market)\tH044 final holdout test (registry)\n")
    firsts = pd.Series({s: first_day("spot", s, ho) for s in UNIV}).dropna()
    firsts = firsts[firsts >= pd.Timestamp("2019-01-01", tz="UTC")]
    X = build(top_n=200, rank_min=1, symbols="all", include_holdout=ho, hold_only_symbols=ho)
    R, U = X["R"], X["U"]
    alt = R.where(U).mean(axis=1) - R["BTCUSDT"]
    mk = R.where(U).mean(axis=1)
    ms = pd.date_range(pd.Timestamp("2019-04-01", tz="UTC"), hi, freq="MS")
    raw = pd.Series({d: np.log1p(((firsts > d - pd.Timedelta(days=90)) & (firsts <= d)).sum()) for d in ms})
    L = raw - raw.rolling(12, min_periods=12).mean().shift(1)
    rows = []
    for d, nxt in zip(ms[:-1], ms[1:]):
        if d < lo or nxt > hi or nxt > R.index[-1] or not np.isfinite(L[d]):
            continue
        w = (R.index > d) & (R.index <= nxt)
        rows.append(dict(month=d, L=L[d], n90=int(np.expm1(raw[d]).round()), alt=float(alt[w].sum()), mkt=float(mk[w].sum())))
    D = pd.DataFrame(rows)
    res = {"partition": partition, "months": len(D), "mean_n90": round(float(D.n90.mean()), 1)}
    for y in ("alt", "mkt"):
        m = sm.OLS(D[y], sm.add_constant(D.L)).fit(cov_type="HAC", cov_kwds={"maxlags": 3})
        res[f"{y}_slope"] = dict(coef_pct=round(float(m.params["L"] * 100), 2), t=round(float(m.tvalues["L"]), 2),
                                 r2=round(float(m.rsquared), 3))
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E059_{partition}_results.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
