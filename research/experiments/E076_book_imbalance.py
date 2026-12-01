"""E076 — H058: order-book depth imbalance (±1% of mid) predicts next-hour perp returns (spec: REGISTRY H058).

Reproduce: python -m research.experiments.E076_book_imbalance validation
(The holdout run is allowed only if validation passes, with the depth files of 2025-01..2026-10.)
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

import src  # noqa: F401
from src.data.binance_archive import RAW, days
from src.data.store import HOLD, LOG, PROC
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
WIN = {"validation": ("2023-01-01", "2024-12-31"), "holdout": ("2025-01-01", "2026-10-31")}
COST = 5e-4


def hourly_imbalance(sym, d0, d1):
    out = []
    for d in days(d0, d1):
        f = RAW / f"futures/um/daily/bookDepth/{sym}/{sym}-bookDepth-{d}.zip"
        if not f.exists():
            continue
        D = pd.read_csv(f)
        ts = pd.to_datetime(D["timestamp"], utc=True)
        D = D[ts.dt.minute >= 50].assign(h=ts[ts.dt.minute >= 50].dt.floor("1h"))
        P = D.pivot_table(index=["h", "timestamp"], columns="percentage", values="notional")
        if not {-1, 1, -5, 5}.issubset(P.columns):
            continue
        i1 = (P[-1] - P[1]) / (P[-1] + P[1])
        i5 = (P[-5] - P[5]) / (P[-5] + P[5])
        g = pd.DataFrame({"i1": i1, "i5": i5}).groupby(level="h").mean()
        out.append(g)
    return pd.concat(out).sort_index()


def ols_t(y, X, lags):
    m = sm.OLS(y, sm.add_constant(X), missing="drop").fit(cov_type="HAC", cov_kwds={"maxlags": lags})
    return m


def analyse(sym, partition):
    lo, hi = WIN[partition]
    cache = PROC / f"um_{sym}_bookdepth_imb_1h_{partition}.parquet"
    if cache.exists():
        I = pd.read_parquet(cache)
    else:
        I = hourly_imbalance(sym, lo, hi)
        I.to_parquet(cache)
    k = pd.read_parquet(PROC / f"um_{sym}_1h.parquet", columns=["close"]).close
    if partition == "holdout":
        k = pd.concat([k, pd.read_parquet(HOLD / f"um_{sym}_1h.parquet", columns=["close"]).close])
    k = k[~k.index.duplicated()].asfreq("1h")
    lr = np.log(k).diff()                       # lr[t] = log close(bar t) - log close(bar t-1): the return of hour t
    D = I.reindex(k.index)
    for c in ("i1", "i5"):
        mu = D[c].rolling(720, min_periods=500).mean().shift(1)
        sd = D[c].rolling(720, min_periods=500).std().shift(1)
        D[f"z{c[1]}"] = (D[c] - mu) / sd
    D["r0"] = lr                                 # return of hour h (contemporaneous with the signal)
    D["y1"] = lr.shift(-1)                       # return of hour h+1
    D["y4"] = lr.shift(-1).rolling(4).sum().shift(-3)
    D["y24"] = lr.shift(-1).rolling(24).sum().shift(-23)
    D["s1"] = np.expm1(D.y1)
    t0, t1 = pd.Timestamp(lo, tz="UTC"), pd.Timestamp(hi, tz="UTC") + pd.Timedelta(hours=22)
    D = D[(D.index >= t0) & (D.index <= t1)]
    W = D.dropna(subset=["z1", "y1"])
    res = {"hours": len(W), "imb1_mean": round(float(W.i1.mean()), 4), "imb1_std": round(float(W.i1.std()), 4)}
    m = ols_t(W.y1, W.z1, 24)
    res["primary"] = dict(slope_bp=round(float(m.params["z1"] * 1e4), 3), t=round(float(m.tvalues["z1"]), 2))
    for y, lag in (("y4", 28), ("y24", 48)):
        w = D.dropna(subset=["z1", y])
        m2 = ols_t(w[y], w.z1, lag)
        res[f"h{y[1:]}"] = dict(slope_bp=round(float(m2.params["z1"] * 1e4), 2), t=round(float(m2.tvalues["z1"]), 2))
    w = D.dropna(subset=["z5", "y1"])
    m3 = ols_t(w.y1, w.z5, 24)
    res["imb5"] = dict(slope_bp=round(float(m3.params["z5"] * 1e4), 3), t=round(float(m3.tvalues["z5"]), 2))
    w = D.dropna(subset=["i1", "y1"])
    m4 = ols_t(w.y1, w.i1, 24)
    res["raw_i1"] = dict(slope_bp_per_unit=round(float(m4.params["i1"] * 1e4), 2), t=round(float(m4.tvalues["i1"]), 2))
    w = D.dropna(subset=["z1", "y1", "r0"])
    m5 = ols_t(w.y1, w[["z1", "r0"]], 24)
    res["control_r0"] = dict(slope_bp=round(float(m5.params["z1"] * 1e4), 3), t=round(float(m5.tvalues["z1"]), 2),
                             r0_coef=round(float(m5.params["r0"]), 4), corr_z1_r0=round(float(w.z1.corr(w.r0)), 3))
    res["by_year"] = {}
    for yr, g in W.groupby(W.index.year):
        mm = ols_t(g.y1, g.z1, 24)
        res["by_year"][str(yr)] = dict(slope_bp=round(float(mm.params["z1"] * 1e4), 3), t=round(float(mm.tvalues["z1"]), 2))
    pos = (np.sign(W.z1) * (W.z1.abs() > 1)).reindex(D.index).fillna(0.0)
    pnl = pos * D.s1.fillna(0) - COST * pos.diff().abs().fillna(pos.abs())
    pnl = pnl.loc[W.index]
    gross = (pos * D.s1.fillna(0)).loc[W.index]
    act = pos.loc[W.index] != 0
    res["economics"] = dict(active_share=round(float(act.mean()), 3),
                            gross_bp_per_active_hour=round(float(gross[act].mean() * 1e4), 2),
                            net_bp_per_hour=round(float(pnl.mean() * 1e4), 3), net_t=round(float(nw_tstat(pnl.to_numpy(), 24)), 2),
                            turnover_per_hour=round(float(pos.diff().abs().loc[W.index].mean()), 3),
                            net_ann_pct=round(float(pnl.mean() * 24 * 365 * 100), 1),
                            net_sharpe=round(float(pnl.mean() / pnl.std() * np.sqrt(24 * 365)), 2))
    return res


def run(partition="validation"):
    if partition == "holdout":
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tum_BTCUSDT_1h, um_ETHUSDT_1h, bookDepth 2025-01..2026-10\tH058 final holdout test (registry)\n")
    res = {"partition": partition, "BTCUSDT": analyse("BTCUSDT", partition), "ETHUSDT": analyse("ETHUSDT", partition)}
    sl = [res[s]["primary"]["slope_bp"] for s in ("BTCUSDT", "ETHUSDT")]
    ts = [res[s]["primary"]["t"] for s in ("BTCUSDT", "ETHUSDT")]
    res["verdict_inputs"] = dict(both_positive=all(x > 0 for x in sl), mean_t=round(float(np.mean(ts)), 2))
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E076_{partition}_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "validation")
