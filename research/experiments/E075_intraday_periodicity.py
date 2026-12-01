"""E075 — H057: same-hour return periodicity in the top-50 cross-section (spec: REGISTRY H057).

Reproduce: python -m research.experiments.E075_intraday_periodicity discovery|validation|holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from src.data.store import HOLD, LOG, PROC
from src.data.xs_panel import build
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2019-07-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01"), "holdout": ("2025-01-01", "2026-11-01")}


def hourly(sym, ho, lo, hi):
    parts = [pd.read_parquet(r / f"spot_{sym}_1h.parquet", columns=["close"]).close
             for r in ((PROC, HOLD) if ho else (PROC,)) if (r / f"spot_{sym}_1h.parquet").exists()]
    c = pd.concat(parts)
    c = c[~c.index.duplicated()].sort_index()
    c.index = c.index + pd.Timedelta(hours=1)
    c = c.loc[lo - pd.Timedelta(days=22):hi]
    return np.log(c).diff()


def slopes(Rh, S):
    x = S.rank(axis=1, pct=True)
    ok = x.notna() & Rh.notna()
    x, y = x.where(ok), Rh.where(ok)
    n = ok.sum(axis=1)
    x = x.sub(x.mean(axis=1), axis=0)
    y = y.sub(y.mean(axis=1), axis=0)
    b = (x * y).sum(axis=1) / (x ** 2).sum(axis=1)
    return b[n >= 30]


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_1h_top50\tH057 final holdout test (registry)\n")
    X = build(top_n=50, rank_min=1, symbols="all", include_holdout=ho, hold_only_symbols=ho)
    U = X["U"].loc[lo - pd.Timedelta(days=1):hi]
    syms = list(U.columns[U.any()])
    Rh = pd.DataFrame({s: hourly(s, ho, lo, hi) for s in syms}).sort_index()
    Rh = Rh.asfreq("1h")
    lags = {k: Rh.shift(24 * k) for k in range(1, 21)}
    cnt = sum(v.notna().astype(int) for v in lags.values())
    S_all = (sum(v.fillna(0) for v in lags.values()) / cnt).where(cnt >= 15)
    cnt2 = cnt - lags[1].notna().astype(int)
    S_2 = ((sum(v.fillna(0) for k, v in lags.items() if k > 1)) / cnt2).where(cnt2 >= 14)
    mem = U.reindex(Rh.index.floor("1D") - pd.Timedelta(days=1)).fillna(False).astype(bool)
    mem.index = Rh.index
    mem = mem.reindex(columns=Rh.columns, fill_value=False)
    sel = (Rh.index > lo) & (Rh.index <= hi)
    Rm, S1, S2 = Rh.where(mem)[sel], S_all.where(mem)[sel], S_2.where(mem)[sel]
    b1, b2 = slopes(Rm, S1), slopes(Rm, S2)
    q = S1.rank(axis=1, pct=True)
    dec = (Rm.where(q > 0.9).mean(axis=1) - Rm.where(q <= 0.1).mean(axis=1)).dropna()
    res = {"partition": partition, "hours": len(b1), "coins_per_hour": round(float(Rm.notna().sum(axis=1).mean()), 1),
           "primary_k1_20": dict(mean_bp=round(float(b1.mean() * 1e4), 3), t=round(float(nw_tstat(b1.values, 24)), 2)),
           "k2_20": dict(mean_bp=round(float(b2.mean() * 1e4), 3), t=round(float(nw_tstat(b2.values, 24)), 2)),
           "decile_spread_bp_per_hour": dict(mean=round(float(dec.mean() * 1e4), 2), t=round(float(nw_tstat(dec.values, 24)), 2)),
           "by_year_bp": {int(y): round(float(g.mean() * 1e4), 3) for y, g in b1.groupby(b1.index.year)}}
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E075_{partition}_results.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
