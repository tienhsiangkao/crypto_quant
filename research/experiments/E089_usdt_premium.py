"""E089 — H071: USDT premium over USDC (Binance USDCUSDT) predicts BTC returns (spec: REGISTRY H071).

Reproduce: python -m research.experiments.E089_usdt_premium discovery|validation
"""
import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

import src  # noqa: F401
from src.data.binance_archive import RAW
from src.data.store import PROC
from src.data.xs_panel import build

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2019-01-01", "2022-12-24"), "validation": ("2023-01-01", "2024-12-24")}


def usdc_hourly():
    out = []
    for f in sorted((RAW / "spot/monthly/klines/USDCUSDT/1h").glob("*.zip")):
        with zipfile.ZipFile(f) as z:
            raw = z.read(z.namelist()[0]).decode()
        D = pd.read_csv(io.StringIO(raw), header=None if raw[0].isdigit() else 0)
        t = D.iloc[:, 0].astype("int64")
        t = np.where(t > 1e14, t // 1000, t)
        out.append(pd.Series(D.iloc[:, 4].astype(float).to_numpy(), index=pd.to_datetime(t, unit="ms", utc=True)))
    s = pd.concat(out).sort_index()
    return s[~s.index.duplicated()]


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    h = usdc_hourly()
    Pd = h.groupby(h.index.floor("1D")).mean()
    Pd.index = Pd.index + pd.Timedelta(days=1)                 # value at d = mean over day d-1
    k = pd.read_parquet(PROC / "spot_BTCUSDT_1h.parquet", columns=["close"]).close
    k.index = k.index + pd.Timedelta(hours=1)
    p = k[k.index.hour == 0]
    p = p[~p.index.duplicated()].asfreq("1D")
    lp = np.log(p)
    m = (-np.log(Pd)).reindex(p.index)
    mu = m.rolling(30, min_periods=20).mean().shift(1)
    sd = m.rolling(30, min_periods=20).std().shift(1)
    z = ((m - mu) / sd).clip(-4, 4)
    X = build(top_n=50, rank_min=1, symbols="all")
    ew = X["R"].where(X["U"].shift(1, fill_value=False)).mean(axis=1)
    D = pd.DataFrame({"z": z, "m": m, "y7": lp.shift(-7) - lp, "y1": lp.shift(-1) - lp,
                      "ew7": ew.shift(-1).rolling(7).sum().shift(-6).reindex(p.index)})
    D = D[(D.index >= lo) & (D.index <= hi)]
    W = D.dropna(subset=["z", "y7"])

    def ols(df, y, x, lags=7):
        df = df.dropna(subset=[y, x])
        mm = sm.OLS(df[y], sm.add_constant(df[x])).fit(cov_type="HAC", cov_kwds={"maxlags": lags})
        return dict(n=len(df), slope_bp=round(float(mm.params[x] * 1e4), 2), t=round(float(mm.tvalues[x]), 2))
    res = {"partition": partition, "days": len(W), "usdt_premium_bp_mean": round(float(W.m.mean() * 1e4), 2),
           "usdt_premium_bp_std": round(float(W.m.std() * 1e4), 2), "primary": ols(W, "y7", "z"),
           "raw_m": ols(D, "y7", "m"), "y1": ols(D, "y1", "z", 2), "top50_ew7": ols(D, "ew7", "z")}
    ex = D[~((D.index >= "2023-03-10") & (D.index <= "2023-03-20"))]
    res["ex_usdc_depeg"] = ols(ex, "y7", "z")
    res["by_year"] = {str(y): ols(g, "y7", "z") for y, g in W.groupby(W.index.year) if len(g) > 60}
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E089_{partition}_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
