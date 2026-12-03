"""E119 — H106: market-wide perp funding predicts lower BTC returns (spec: REGISTRY H106).

Reproduce: python -m research.experiments.E119_funding_btc discovery|validation|holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

import src  # noqa: F401
from research.experiments.E044_listing_drift import PERP_MAP
from src.data.store import HOLD, LOG, PROC
from src.data.xs_panel import build

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2020-07-01", "2022-12-24"), "validation": ("2023-01-01", "2024-12-24"), "holdout": ("2025-01-01", "2026-10-24")}


def funding(perp, ho):
    parts = [pd.read_parquet(r / f"um_{perp}_funding.parquet").funding_rate for r in ((PROC, HOLD) if ho else (PROC,))
             if (r / f"um_{perp}_funding.parquet").exists()]
    if not parts:
        return None
    f = pd.concat(parts)
    f = f[~f.index.duplicated()].sort_index()
    # 7-day sum known at 00:00 UTC of day t: settlements in (t-7d, t]
    daily = f.groupby(f.index.ceil("1D")).sum()          # settlements in (d-1, d] stamped at d 00:00
    daily = daily.asfreq("1D", fill_value=0.0)
    return daily.rolling(7, min_periods=7).sum() * 365 / 7


def ols(df, y, x, lags):
    df = df.dropna(subset=[y, x])
    r = sm.OLS(df[y], sm.add_constant(df[x])).fit(cov_type="HAC", cov_kwds={"maxlags": lags})
    return dict(n=len(df), slope_bp=round(float(r.params[x] * 1e4), 2), t=round(float(r.tvalues[x]), 2))


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot/um 1h + um funding (top-50)\tH106 final holdout test (registry)\n")
    X = build(top_n=50, rank_min=1, symbols="all", include_holdout=ho, hold_only_symbols=ho)
    P, R, U = X["P"], X["R"], X["U"].copy()
    U["BTCUSDT"] = True
    fb = funding("BTCUSDT", ho).reindex(P.index)
    F = {}
    for s in U.columns[U.any()]:
        f = funding(PERP_MAP.get(s, s), ho)
        if f is not None:
            F[s] = f.reindex(P.index)
    FM = pd.DataFrame(F).where(U[list(F)]).median(axis=1).where(pd.DataFrame(F).where(U[list(F)]).notna().sum(axis=1) >= 10)
    z = lambda s: ((s - s.rolling(180, min_periods=120).mean()) / s.rolling(180, min_periods=120).std()).clip(-4, 4)
    lp = np.log(P["BTCUSDT"])
    alt = R.where(X["U"]).mean(axis=1)                    # equal-weight top-50 alt basket (BTC excluded), daily log
    D = pd.DataFrame({"zb": z(fb), "zm": z(FM), "fb": fb, "y7": lp.shift(-7) - lp, "y30": lp.shift(-30) - lp, "y1": lp.shift(-1) - lp,
                      "alt7": alt[::-1].rolling(7).sum()[::-1].shift(-1)})
    D = D[(D.index >= lo) & (D.index <= hi)]
    res = {"partition": partition, "fb_ann_mean_pct": round(float(D.fb.mean() * 100), 2), "primary": ols(D, "y7", "zb", 7),
           "market_median_z": ols(D, "y7", "zm", 7), "raw_level": ols(D, "y7", "fb", 7), "y30": ols(D, "y30", "zb", 30),
           "alt_basket_7d": ols(D, "alt7", "zb", 7),
           "by_year": {str(y): ols(g, "y7", "zb", 7) for y, g in D.groupby(D.index.year) if len(g) > 60}}
    pos = -np.sign(D.zb.where(D.zb.abs() > 1, 0.0)).fillna(0.0)
    pnl = (pos * np.expm1(D.y1) - 0.0010 * pos.diff().abs().fillna(pos.abs())).dropna()
    res["trade_descriptive"] = dict(days=len(pnl), in_market=round(float((pos != 0).mean()), 3), ann_pct=round(float(pnl.mean() * 365 * 100), 1),
                                    sharpe=round(float(pnl.mean() / pnl.std() * np.sqrt(365)), 2))
    p = res["primary"]
    res["pass"] = bool(p["slope_bp"] < 0 and p["t"] <= (-2.0 if partition == "discovery" else -1.65))
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E119_{partition}_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
