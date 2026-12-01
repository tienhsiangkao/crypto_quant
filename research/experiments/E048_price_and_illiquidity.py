"""E048 — H034 (nominal price) and H035 (Amihud illiquidity) monthly cross-sectional tests (spec: REGISTRY).

Reproduce: python -m research.experiments.E048_price_and_illiquidity discovery|validation|holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from src.data.store import HOLD, LOG, PROC
from src.data.xs_panel import STABLE, build
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2018-07-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01"),
       "holdout": ("2025-01-01", "2026-10-01")}
COST = 0.0015


def daily_qv(cols, ho):
    out = {}
    for s in cols:
        parts = [pd.read_parquet(PROC / f"spot_{s}_1h.parquet", columns=["quote_volume"])] if (PROC / f"spot_{s}_1h.parquet").exists() else []
        if ho and (HOLD / f"spot_{s}_1h.parquet").exists():
            parts.append(pd.read_parquet(HOLD / f"spot_{s}_1h.parquet", columns=["quote_volume"]))
        if parts:
            v = pd.concat(parts).quote_volume
            v = v[~v.index.duplicated()].resample("1D").sum(min_count=1)
            v.index = v.index + pd.Timedelta(days=1)            # volume of day d-1 labelled d (known at d)
            out[s] = v
    return pd.DataFrame(out)


def fm(D, cols):
    """Monthly FM slopes of ret on demeaned ranks of cols (multiple regressors allowed)."""
    out = []
    for m, g in D.groupby("month"):
        if len(g) < 20:
            continue
        X = np.column_stack([(g[c].rank(pct=True) - 0.5) - (g[c].rank(pct=True) - 0.5).mean() for c in cols])
        y = g.ret.values - g.ret.mean()
        b = np.linalg.lstsq(X, y, rcond=None)[0]
        out.append((m, *b))
    return pd.DataFrame(out, columns=["month", *cols]).set_index("month")


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_1h_all_universe\tH034/H035 final holdout test (registry)\n")
    X = build(top_n=200, rank_min=1, symbols="all", include_holdout=ho, hold_only_symbols=ho)
    R, U, P = X["R"], X["U"], X["P"]
    mkt = R.where(U).mean(axis=1)
    AB = R.sub(mkt, axis=0)
    QV = daily_qv([c for c in R.columns if c not in STABLE], ho).reindex(R.index)
    illiq = (R.abs() / QV.where(QV > 0)).rolling(30, min_periods=20).mean()
    vol30 = QV.rolling(30, min_periods=20).mean()
    months = pd.date_range(lo, hi, freq="MS", tz="UTC")
    rows = []
    for d, nxt in zip(months[:-1], months[1:]):
        if nxt > AB.index[-1]:
            continue
        seg = AB.loc[(AB.index > d) & (AB.index <= nxt)]
        for t in U.columns[U.loc[d]]:
            a = seg[t]
            if a.notna().mean() < 0.8 or not np.isfinite(P.at[d, t]) or not np.isfinite(illiq.at[d, t]):
                continue
            rows.append(dict(month=d, ticker=t, ret=float(a.sum()), logp=float(np.log(P.at[d, t])),
                             amihud=float(illiq.at[d, t]), vol=float(vol30.at[d, t])))
    D = pd.DataFrame(rows)
    res = {"partition": partition, "months": int(D.month.nunique()), "coins_per_month": round(float(D.groupby("month").size().mean()), 1)}
    for name, col, ctrl in (("H034_price", "logp", "vol"), ("H035_amihud", "amihud", "logp")):
        b = fm(D, [col])[col]
        b2 = fm(D, [col, ctrl])[col]
        qs = []
        for m, g in D.groupby("month"):
            if len(g) < 20:
                continue
            q = g[col].rank(pct=True)
            qs.append(g.ret[q > 0.8].mean() - g.ret[q <= 0.2].mean())
        qs = np.array(qs)
        res[name] = dict(primary_mean_pct=round(float(b.mean() * 100), 2), t=round(float(nw_tstat(b.values, 3)), 2), months=len(b),
                         controlled_mean_pct=round(float(b2.mean() * 100), 2), controlled_t=round(float(nw_tstat(b2.values, 3)), 2),
                         quintile_top_minus_bottom_pct=round(float(qs.mean() * 100), 2), quintile_t=round(float(nw_tstat(qs, 3)), 2),
                         by_year_pct={int(y): round(float(g.mean() * 100), 2) for y, g in b.groupby(b.index.year)})
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E048_{partition}_results.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
