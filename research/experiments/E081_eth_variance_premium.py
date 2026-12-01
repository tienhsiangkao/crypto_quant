"""E081 — H063: ETH implied variance (ETHBVOL^2) vs subsequently realized 30-day variance (spec: REGISTRY H063).

Reproduce: python -m research.experiments.E081_eth_variance_premium validation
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
WIN = {"validation": ("2023-07-01", "2024-12-01"), "holdout": ("2025-01-01", "2026-10-01")}


def run(partition="validation"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    assert partition == "validation", "H063: BVOL-family holdout is spent"
    ho = False
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\toption_ETHBVOL_daily, spot_ETHUSDT_1h\tH063 (no holdout permitted) test (registry)\n")
    bv = pd.read_parquet(PROC / "option_ETHBVOL_daily.parquet").bvol
    k = pd.read_parquet(PROC / "spot_ETHUSDT_1h.parquet", columns=["close"]).close
    if ho:
        bv = pd.concat([bv, pd.read_parquet(HOLD / "option_ETHBVOL_daily.parquet").bvol])
        k = pd.concat([k, pd.read_parquet(HOLD / "spot_ETHUSDT_1h.parquet", columns=["close"]).close])
    k.index = k.index + pd.Timedelta(hours=1)
    p = k[k.index.hour == 0]
    p = p[~p.index.duplicated()].asfreq("1D")
    r = np.log(p).diff()
    bv.index = bv.index.floor("1D")
    bv = bv[~bv.index.duplicated(keep="last")].reindex(r.index)
    r2 = r ** 2
    fwd = 365 * r2[::-1].rolling(30, min_periods=28).mean()[::-1].shift(-1)
    iv = (bv / 100) ** 2
    D = pd.DataFrame({"iv": iv, "rv": fwd, "bvol": bv}).loc[lo:hi - pd.Timedelta(days=1)].dropna()
    D["vrp"] = D.iv - D.rv
    D["volpts"] = D.bvol - 100 * np.sqrt(D.rv)
    med90 = bv.rolling(90, min_periods=60).median().reindex(D.index)
    M = D[D.index.day == 1]
    res = {"partition": partition, "days": len(D), "mean_iv": round(float(D.iv.mean()), 4), "mean_rv_fwd": round(float(D.rv.mean()), 4),
           "primary_mean_vrp": round(float(D.vrp.mean()), 4), "primary_t_nw30": round(float(nw_tstat(D.vrp.values, 30)), 2),
           "median_vrp": round(float(D.vrp.median()), 4), "share_positive": round(float((D.vrp > 0).mean()), 3),
           "mean_volpts": round(float(D.volpts.mean()), 2), "median_volpts": round(float(D.volpts.median()), 2),
           "monthly": dict(n=len(M), mean=round(float(M.vrp.mean()), 4), sharpe_ann=round(float(M.vrp.mean() / M.vrp.std(ddof=1) * np.sqrt(12)), 2),
                           worst=round(float(M.vrp.min()), 4), share_pos=round(float((M.vrp > 0).mean()), 2)),
           "bvol_above_90d_median": round(float(D.vrp[D.bvol > med90].mean()), 4), "bvol_below_90d_median": round(float(D.vrp[D.bvol <= med90].mean()), 4)}
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E081_{partition}_results.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "validation")
