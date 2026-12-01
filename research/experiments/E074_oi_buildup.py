"""E074 — H056: 30-day growth of BTC perp open interest (in coins) predicts BTC returns (spec: REGISTRY H056).

Reproduce: python -m research.experiments.E074_oi_buildup discovery|validation|holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

import src  # noqa: F401
from src.data.store import HOLD, LOG, PROC

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2020-10-01", "2022-12-02"), "validation": ("2023-01-01", "2024-12-02"), "holdout": ("2025-01-01", "2026-10-01")}
COST = 5e-4


def series(sym, ho):
    m = pd.read_parquet(PROC / f"um_{sym}_metrics.parquet", columns=["oi"]).oi
    k = pd.read_parquet(PROC / f"spot_{sym}_1h.parquet", columns=["close"]).close
    if ho:
        if (HOLD / f"um_{sym}_metrics.parquet").exists():
            m = pd.concat([m, pd.read_parquet(HOLD / f"um_{sym}_metrics.parquet", columns=["oi"]).oi])
        k = pd.concat([k, pd.read_parquet(HOLD / f"spot_{sym}_1h.parquet", columns=["close"]).close])
    m = m[(m > 0)].sort_index()
    m = m[~m.index.duplicated()]
    days = pd.date_range(m.index[0].ceil("1D"), m.index[-1].floor("1D"), freq="1D")
    oi = m.reindex(m.index.union(days)).ffill(limit=12).reindex(days)          # last value within 1 hour before d
    k.index = k.index + pd.Timedelta(hours=1)
    p = k[k.index.hour == 0]
    p = p[~p.index.duplicated()].asfreq("1D")
    lp = np.log(p)
    D = pd.DataFrame({"G": np.log(oi) - np.log(oi.shift(30)),
                      "y30": lp.shift(-30) - lp, "y7": lp.shift(-7) - lp, "s30": np.expm1(lp.shift(-30) - lp)})
    return D, lp


def ols(D, y, lags):
    d = D[["G", y]].dropna()
    m = sm.OLS(d[y], sm.add_constant(d.G)).fit(cov_type="HAC", cov_kwds={"maxlags": lags})
    return dict(n=len(d), slope=round(float(m.params.G), 4), t=round(float(m.tvalues.G), 2), r2=round(float(m.rsquared), 3))


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tum_BTCUSDT_metrics, um_ETHUSDT_metrics, spot_BTCUSDT_1h, spot_ETHUSDT_1h\tH056 final holdout test (registry)\n")
    res = {"partition": partition}
    for sym in ("BTCUSDT", "ETHUSDT"):
        D, lp = series(sym, ho)
        med = D.G.rolling(365, min_periods=180).median()
        W = D.loc[lo:hi]
        r = {"mean_G": round(float(W.G.mean()), 3), "sd_G": round(float(W.G.std()), 3),
             "slope_30d": ols(W, "y30", 30), "slope_7d": ols(W, "y7", 7), "slope_30d_simple": ols(W, "s30", 30)}
        mon = [d for d in W.index if d.weekday() == 0 and d + pd.Timedelta(days=7) <= hi + pd.Timedelta(days=30)]
        wk = (lp.shift(-7) - lp).reindex(mon)
        on = (D.G < med).reindex(mon).astype(float)
        pnl = (on * wk - COST * on.diff().abs().fillna(on.iloc[0])).dropna()
        bh = wk.reindex(pnl.index)
        r["timing_book"] = dict(weeks=len(pnl), share_on=round(float(on.mean()), 2), ann_pct=round(float(pnl.mean() * 52 * 100), 1),
                                sharpe=round(float(pnl.mean() / pnl.std() * np.sqrt(52)), 2),
                                buyhold_ann_pct=round(float(bh.mean() * 52 * 100), 1), buyhold_sharpe=round(float(bh.mean() / bh.std() * np.sqrt(52)), 2))
        res[sym] = r
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E074_{partition}_results.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
