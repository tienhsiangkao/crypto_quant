"""E098 — H080: perp prices lead spot prices in altcoins, beyond bid-ask bounce (spec: REGISTRY H080).

Reproduce: python -m research.experiments.E098_perp_leads_spot discovery|validation|holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E044_listing_drift import PERP_MAP
from research.experiments.E095_pump_reversal import load
from src.data.store import HOLD, LOG, PROC
from src.data.xs_panel import STABLE
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2020-01-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01"), "holdout": ("2025-01-01", "2026-11-01")}


def panels(lo, hi, ho):
    S, Pp = {}, {}
    for s, p in PERP_MAP.items():
        if s in STABLE or s in ("BTCUSDT", "ETHUSDT") or not p:
            continue
        a = load(f"spot_{s}_1h.parquet", ho, ["close"])
        b = load(f"um_{p}_1h.parquet", ho, ["close"])
        if a is None or b is None:
            continue
        a, b = a.close.loc[lo - pd.Timedelta(days=2): hi], b.close.loc[lo - pd.Timedelta(days=2): hi]
        if a.notna().sum() < 500 or b.notna().sum() < 500:
            continue
        S[s], Pp[s] = a, b
    idx = pd.date_range(lo - pd.Timedelta(days=2), hi, freq="1h", tz="UTC", inclusive="left")
    return pd.DataFrame(S).reindex(idx), pd.DataFrame(Pp).reindex(idx)


def hourly_slopes(dev, y):
    """Cross-sectional slope of y on demeaned rank of dev, per hour (rows with >= 20 coins)."""
    ok = dev.notna() & y.notna()
    n = ok.sum(axis=1)
    rk = dev.where(ok).rank(axis=1, pct=True)
    rk = rk.sub(rk.mean(axis=1), axis=0)
    yy = y.where(ok).sub(y.where(ok).mean(axis=1), axis=0)
    b = (rk * yy).sum(axis=1) / (rk ** 2).sum(axis=1)
    return b[n >= 20].dropna()


def decile_spread(dev, y):
    ok = dev.notna() & y.notna()
    q = dev.where(ok).rank(axis=1, pct=True)
    top, bot = y.where(q > 0.9).mean(axis=1), y.where(q <= 0.1).mean(axis=1)
    s = (top - bot)[ok.sum(axis=1) >= 20].dropna()
    return s


def stat(b, lags=24):
    return dict(hours=len(b), mean_bp=round(float(b.mean() * 1e4), 3), t=round(float(nw_tstat(b.values, lags)), 2))


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_*_1h + um_*_1h (perp-listed)\tH080 final holdout test (registry)\n")
    S, Pp = panels(lo, hi, ho)
    b = np.log(Pp / S)                                # index = bar open time; close of bar h
    dev = b - b.rolling(24, min_periods=20).mean().shift(1)
    rs, rp = np.log(S).diff(), np.log(Pp).diff()      # return of bar at its open-time index
    keep = (dev.index >= lo) & (dev.index + pd.Timedelta(hours=3) < hi)
    dev = dev[keep]
    y2, y1, yp2 = rs.shift(-2).loc[dev.index], rs.shift(-1).loc[dev.index], rp.shift(-2).loc[dev.index]
    prim = hourly_slopes(dev, y2)
    res = {"partition": partition, "coins": S.shape[1], "median_coins_per_hour": int((dev.notna() & y2.notna()).sum(axis=1).median()),
           "basis_dev_sd_bp": round(float(dev.stack().std() * 1e4), 1),
           "primary_skip1_spot": stat(prim), "unskipped_spot_h1": stat(hourly_slopes(dev, y1)), "perp_h2": stat(hourly_slopes(dev, yp2))}
    res["by_year_primary"] = {int(y): stat(g) for y, g in prim.groupby(prim.index.year)}
    sp = decile_spread(dev, y2)
    res["decile_spread_spot_h2"] = dict(stat(sp), break_even_vs_20bp_round_trip=bool(sp.mean() > 0.002))
    res["decile_spread_spot_h1"] = stat(decile_spread(dev, y1))
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E098_{partition}_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
