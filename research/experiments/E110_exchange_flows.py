"""E110 — H097: net exchange inflows predict lower BTC (and ETH) returns (spec: REGISTRY H097).

Data: data/{processed,holdout}/coinmetrics_flows_daily.parquet (scripts/fetch_coinmetrics.py) + Binance spot 1h closes.
Reproduce: python -m research.experiments.E110_exchange_flows discovery|validation|holdout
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
WIN = {"discovery": ("2018-01-01", "2022-12-24"), "validation": ("2023-01-01", "2024-12-24"), "holdout": ("2025-01-01", "2026-10-24")}


def closes(sym, ho):
    k = pd.concat([pd.read_parquet(r / f"spot_{sym}_1h.parquet", columns=["close"]).close for r in ((PROC, HOLD) if ho else (PROC,))])
    k = k[~k.index.duplicated()].sort_index()
    k.index = k.index + pd.Timedelta(hours=1)
    return k[k.index.hour == 0].asfreq("1D")


def ols(df, y, x, lags):
    df = df.dropna(subset=[y, x])
    r = sm.OLS(df[y], sm.add_constant(df[x])).fit(cov_type="HAC", cov_kwds={"maxlags": lags})
    return dict(n=len(df), slope_bp=round(float(r.params[x] * 1e4), 2), t=round(float(r.tvalues[x]), 2))


def frame(asset, ho, lo, hi):
    F = pd.read_parquet(PROC / "coinmetrics_flows_daily.parquet")
    if ho:
        F = pd.concat([F, pd.read_parquet(HOLD / "coinmetrics_flows_daily.parquet")])
    F = F[F.asset == asset].drop_duplicates("date").set_index("date").sort_index().asfreq("1D")
    nf = (F.FlowInExUSD - F.FlowOutExUSD) / F.CapMrktCurUSD
    inf = F.FlowInExUSD / F.CapMrktCurUSD
    z = lambda s: ((s - s.rolling(90, min_periods=60).mean()) / s.rolling(90, min_periods=60).std()).clip(-4, 4)
    # value of day D-2 is used at t = 00:00 of day D (one extra day for publication)
    zz, zi = z(nf).shift(2), z(inf).shift(2)
    p = closes(f"{asset.upper()}USDT", ho)
    lp = np.log(p)
    D = pd.DataFrame({"z": zz.reindex(p.index), "zin": zi.reindex(p.index), "y7": lp.shift(-7) - lp, "y1": lp.shift(-1) - lp})
    return D[(D.index >= lo) & (D.index <= hi)]


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_BTC/ETHUSDT_1h + coinmetrics_flows_daily 2025-26\tH097 final holdout test (registry)\n")
    res = {"partition": partition}
    for a in ("btc", "eth"):
        D = frame(a, ho, lo, hi)
        r = {"primary_y7": ols(D, "y7", "z", 7), "y1": ols(D, "y1", "z", 2), "inflow_only_y7": ols(D, "y7", "zin", 7),
             "by_year_y7": {str(y): ols(g, "y7", "z", 7) for y, g in D.groupby(D.index.year) if len(g) > 60}}
        pos = -np.sign(D.z.where(D.z.abs() > 1, 0.0)).fillna(0.0)
        pnl = (pos * np.expm1(D.y1) - 0.0010 * pos.diff().abs().fillna(pos.abs())).dropna()
        r["trade_descriptive"] = dict(days=len(pnl), in_market=round(float((pos != 0).mean()), 3), ann_pct=round(float(pnl.mean() * 365 * 100), 1),
                                      sharpe=round(float(pnl.mean() / pnl.std() * np.sqrt(365)), 2))
        res[a] = r
    b, e = res["btc"]["primary_y7"], res["eth"]["primary_y7"]
    gate = -2.0 if partition == "discovery" else -1.65
    res["pass"] = bool(b["slope_bp"] < 0 and b["t"] <= gate and e["slope_bp"] < 0)
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E110_{partition}_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
