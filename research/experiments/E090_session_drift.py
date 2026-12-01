"""E090 — H072: BTC earns its return outside US trading hours (spec: REGISTRY H072).

Reproduce: python -m research.experiments.E090_session_drift discovery|validation|holdout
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
WIN = {"discovery": ("2018-01-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01"), "holdout": ("2025-01-01", "2026-11-01")}
COST = 5e-4


def hourly(sym, ho):
    k = pd.read_parquet(PROC / f"spot_{sym}_1h.parquet", columns=["close"]).close
    if ho:
        k = pd.concat([k, pd.read_parquet(HOLD / f"spot_{sym}_1h.parquet", columns=["close"]).close])
    k = k[~k.index.duplicated()].asfreq("1h")
    return np.log(k).diff()          # r at open time t = return of bar t (close t / close t-1h): bar t spans [t, t+1h)


def analyse(sym, lo, hi, ho):
    r = hourly(sym, ho)
    r = r[(r.index >= lo) & (r.index < hi)].dropna()
    wk = r.index.weekday < 5
    us = wk & (r.index.hour >= 14) & (r.index.hour <= 20)
    day = r.index.floor("1D")
    Wd = pd.DataFrame({"r": r, "us": us, "wk": wk, "day": day})
    Wd = Wd[Wd.wk]
    g = Wd.groupby(["day", "us"]).r.mean().unstack()
    Dd = (g[False] - g[True]).dropna()
    out = dict(weekdays=len(Dd), diff_bp_per_hour=round(float(Dd.mean() * 1e4), 3), t=round(float(nw_tstat(Dd.values, 5)), 2),
               us_bp_per_hour=round(float(r[us].mean() * 1e4), 3), other_weekday_bp_per_hour=round(float(r[wk & ~us].mean() * 1e4), 3),
               weekend_bp_per_hour=round(float(r[~wk].mean() * 1e4), 3))
    out["by_year"] = {str(y): dict(diff=round(float(x.mean() * 1e4), 3), t=round(float(nw_tstat(x.values, 5)), 2)) for y, x in Dd.groupby(Dd.index.year)}
    # strategy: long except weekday 14:00-21:00 UTC; simple returns; one exit + one re-entry per weekday
    s = np.expm1(r)
    pos = (~us).astype(float)
    pnl = pos * s - COST * pd.Series(pos, index=r.index).diff().abs().fillna(0)
    daily = pnl.groupby(day).apply(lambda x: np.prod(1 + x) - 1)
    bh = s.groupby(day).apply(lambda x: np.prod(1 + x) - 1)
    out["strategy"] = dict(ann_pct=round(float(daily.mean() * 365 * 100), 1), sharpe=round(float(daily.mean() / daily.std() * np.sqrt(365)), 2),
                           buyhold_ann_pct=round(float(bh.mean() * 365 * 100), 1), buyhold_sharpe=round(float(bh.mean() / bh.std() * np.sqrt(365)), 2))
    return out, Dd


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_BTCUSDT_1h, spot_ETHUSDT_1h\tH072 final holdout test (registry)\n")
    res = {"partition": partition}
    res["BTCUSDT"], Dd = analyse("BTCUSDT", lo, hi, ho)
    res["ETHUSDT"], _ = analyse("ETHUSDT", lo, hi, ho)
    res["primary"] = {k: res["BTCUSDT"][k] for k in ("weekdays", "diff_bp_per_hour", "t")}
    etf = pd.Timestamp("2024-01-11", tz="UTC")
    if hi > etf > lo:
        post, pre = Dd[Dd.index >= etf], Dd[Dd.index < etf]
        res["etf_split"] = dict(pre=dict(diff=round(float(pre.mean() * 1e4), 3), t=round(float(nw_tstat(pre.values, 5)), 2)),
                                post=dict(diff=round(float(post.mean() * 1e4), 3), t=round(float(nw_tstat(post.values, 5)), 2)))
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E090_{partition}_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
