"""E107 — H094: Coinbase premium over Binance predicts BTC returns (spec: REGISTRY H094).

Coinbase daily closes: data/raw/coinbase/BTC-USD_daily_close.txt (whole USD; value i = close at 2017-12-02 + i days 00:00 UTC).
Reproduce: python -m research.experiments.E107_coinbase_premium discovery|validation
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


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    v = [float(x) for x in (ROOT / "data/raw/coinbase/BTC-USD_daily_close.txt").read_text(encoding="utf-8").strip().split(",")]
    cb = pd.Series(v, index=pd.date_range("2017-12-02", periods=len(v), freq="1D", tz="UTC"))
    k = pd.read_parquet(PROC / "spot_BTCUSDT_1h.parquet", columns=["close"]).close
    if partition == "holdout":
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_BTCUSDT_1h + coinbase BTC-USD daily 2025-26\tH094b final holdout test (registry)\n")
        h = [float(x) for x in (HOLD / "coinbase_BTC-USD_daily_close_2024-11-01.txt").read_text(encoding="utf-8").strip().split(",")]
        ch = pd.Series(h, index=pd.date_range("2024-11-02", periods=len(h), freq="1D", tz="UTC"))
        ov = cb.index.intersection(ch.index)
        assert (cb[ov] - ch[ov]).abs().max() <= 1, "Coinbase overlap mismatch"
        cb = pd.concat([cb[cb.index < ch.index[0]], ch])
        k = pd.concat([k, pd.read_parquet(HOLD / "spot_BTCUSDT_1h.parquet", columns=["close"]).close])
    k.index = k.index + pd.Timedelta(hours=1)
    bn = k[k.index.hour == 0]
    bn = bn[~bn.index.duplicated()].asfreq("1D")
    m = np.log(cb / bn.reindex(cb.index))
    mu, sd = m.rolling(30, min_periods=20).mean().shift(1), m.rolling(30, min_periods=20).std().shift(1)
    z = ((m - mu) / sd).clip(-4, 4)
    lp = np.log(bn)
    D = pd.DataFrame({"z": z, "m": m, "y7": (lp.shift(-7) - lp).reindex(z.index), "y1": (lp.shift(-1) - lp).reindex(z.index)})
    D = D[(D.index >= lo) & (D.index <= hi)]

    def ols(df, y, x, lags=7):
        df = df.dropna(subset=[y, x])
        r = sm.OLS(df[y], sm.add_constant(df[x])).fit(cov_type="HAC", cov_kwds={"maxlags": lags})
        return dict(n=len(df), slope_bp=round(float(r.params[x] * 1e4), 2), t=round(float(r.tvalues[x]), 2))
    res = {"partition": partition, "premium_bp_mean": round(float(D.m.mean() * 1e4), 2), "premium_bp_sd": round(float(D.m.std() * 1e4), 2),
           "primary": ols(D, "y7", "z"), "y1": ols(D, "y1", "z", 2), "raw_m": ols(D, "y7", "m")}
    res["by_year"] = {str(y): ols(g, "y7", "z") for y, g in D.groupby(D.index.year) if len(g) > 60}
    etf = pd.Timestamp("2024-01-11", tz="UTC")
    if hi > etf:
        res["etf_era"] = ols(D[D.index >= etf], "y7", "z")
    if partition in ("validation", "holdout"):                       # H094b economics (registered with H094b)
        pos = np.sign(D.z.where(D.z.abs() > 1, 0.0)).fillna(0.0)
        nxt = np.expm1(D.y1)
        pnl = (pos * nxt - 0.0010 * pos.diff().abs().fillna(pos.abs())).dropna()
        res["H094b_primary"] = res["y1"]
        res["H094b_pass"] = bool(res["y1"]["slope_bp"] > 0 and res["y1"]["t"] >= 1.65)
        res["H094b_trade"] = dict(days=len(pnl), share_in_market=round(float((pos != 0).mean()), 3), ann_pct=round(float(pnl.mean() * 365 * 100), 1),
                                  sharpe=round(float(pnl.mean() / pnl.std() * np.sqrt(365)), 2))
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E107_{partition}_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
