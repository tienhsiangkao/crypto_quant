"""E047 — H033: retail crowd positioning (all-account long/short ratio) is contrarian (spec: REGISTRY H033).

Reproduce: python -m research.experiments.E047_crowd_positioning discovery|validation|holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from src.data.store import HOLD, LOG, PROC
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2022-01-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01"),
       "holdout": ("2025-01-01", "2026-11-01")}
COST = 5e-4


def load(partition):
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tum_*_metrics (22), um_*_1h\tH033 final holdout test (registry)\n")
    M, P = {}, {}
    for f in sorted(PROC.glob("um_*_metrics.parquet")):
        s = f.name.split("_")[1]
        m = pd.read_parquet(f)
        k = pd.read_parquet(PROC / f"um_{s}_1h.parquet", columns=["close"])
        if ho:
            if (HOLD / f.name).exists():
                m = pd.concat([m, pd.read_parquet(HOLD / f.name)])
            if (HOLD / f"um_{s}_1h.parquet").exists():
                k = pd.concat([k, pd.read_parquet(HOLD / f"um_{s}_1h.parquet", columns=["close"])])
        m = m[m.index.hour.isin([0]) & (m.index.minute == 0)]
        m.index = m.index.floor("1D")
        M[s] = m[~m.index.duplicated()]
        c = k.close
        c.index = c.index + pd.Timedelta(hours=1)
        c = c[c.index.hour == 0]
        P[s] = c[~c.index.duplicated()]
    return M, pd.DataFrame(P).asfreq("1D")


def zscore(df):
    mu = df.rolling(30, min_periods=20).mean().shift(1)
    sd = df.rolling(30, min_periods=20).std().shift(1)
    return (df - mu) / sd


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    M, P = load(partition)
    sig = {c: zscore(pd.DataFrame({s: m[c] for s, m in M.items()}).asfreq("1D")) for c in ("ls_count", "top_ls_pos", "taker_ls_vol")}
    sig["smart_minus_crowd"] = sig["top_ls_pos"] - sig["ls_count"]
    lp = np.log(P)
    fwd = {h: (lp.shift(-h) - lp) for h in (1, 3)}

    def slopes(z, y):
        z, y = z.reindex(y.index)[y.columns], y
        ok = z.notna() & y.notna()
        x = z.where(ok).rank(axis=1, pct=True) - 0.5
        x = x.sub(x.mean(axis=1), axis=0)
        yy = y.where(ok)
        yy = yy.sub(yy.mean(axis=1), axis=0)
        b = (x * yy).sum(axis=1) / (x * x).sum(axis=1)
        b = b.where(ok.sum(axis=1) >= 10)
        return b[(b.index >= lo) & (b.index < hi)].dropna()

    res = {"partition": partition}
    for name in ("ls_count", "top_ls_pos", "smart_minus_crowd", "taker_ls_vol"):
        for h in (3, 1):
            b = slopes(sig[name], fwd[h])
            key = f"{name}_h{h}" if not (name == "ls_count" and h == 3) else "primary_ls_count_h3"
            res[key] = dict(mean_bp=round(float(b.mean() * 1e4), 2), t=round(float(nw_tstat(b.values, 5)), 2), days=len(b))
    # economics: short the crowd-long tercile / long the crowd-short tercile, 3-day staggered, daily 1-day returns
    z = sig["ls_count"]
    r1 = fwd[1]
    q = z.rank(axis=1, pct=True)
    w = (-(q > 2 / 3).astype(float).div((q > 2 / 3).sum(axis=1), axis=0) + (q <= 1 / 3).astype(float).div((q <= 1 / 3).sum(axis=1), axis=0)).fillna(0)
    W = sum(w.shift(k).fillna(0) for k in range(3)) / 3
    pnl = (W * r1.reindex(W.index)).sum(axis=1) - COST * W.diff().abs().sum(axis=1)
    pnl = pnl[(pnl.index >= lo) & (pnl.index < hi)]
    res["tercile_book"] = dict(ann_ret_pct=round(float(pnl.mean() * 365 * 100), 1), sharpe=round(float(pnl.mean() / pnl.std() * np.sqrt(365)), 2),
                               maxdd_pct=round(float((pnl.cumsum() - pnl.cumsum().cummax()).min() * 100), 1))
    res["perps"] = len(M)
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E047_{partition}_results.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
