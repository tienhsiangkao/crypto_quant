"""E106 — H093: a collapse in trading volume precedes underperformance (delisting risk) (spec: REGISTRY H093).

Reproduce: python -m research.experiments.E106_volume_collapse discovery|validation|holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E095_pump_reversal import load, perp_start
from src.data.store import HOLD, LOG, PROC
from src.data.xs_panel import STABLE
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2018-01-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01"), "holdout": ("2025-01-01", "2026-11-01")}
D1 = pd.Timedelta(days=1)


def daily(name, ho):
    k = load(name, ho, ["close", "quote_volume"])
    if k is None:
        return None
    c = k.close.copy()
    c.index = c.index + pd.Timedelta(hours=1)
    px = c[c.index.hour == 0]
    v = k.quote_volume.resample("1D").sum(min_count=12)
    v.index = v.index + D1
    return pd.DataFrame({"px": px, "v": v}).asfreq("1D")


def dstat(D, col, lags=30):
    x = D.groupby(D.d)[col].mean().dropna()
    return dict(events=int(D[col].notna().sum()), mean_pct=round(float(D[col].mean() * 100), 2), median_pct=round(float(D[col].median() * 100), 2),
                share_neg=round(float((D[col] < 0).mean()), 3), t_daily=round(float(nw_tstat(x.values, lags)), 2) if len(x) > 5 else None)


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_*_1h (all)\tH093 final holdout test (registry)\n")
    btc = daily("spot_BTCUSDT_1h.parquet", ho)
    rb = np.log(btc.px).diff()
    files = {f.name for f in PROC.glob("spot_*_1h.parquet")} | ({f.name for f in HOLD.glob("spot_*_1h.parquet")} if ho else set())
    cand, data, placebo = [], {}, []
    rng = np.random.default_rng(7)
    for name in sorted(files):
        s = name.split("_")[1]
        if s in STABLE or s in ("BTCUSDT", "ETHUSDT"):
            continue
        X = daily(name, ho)
        if X is None:
            continue
        first, last = X.px.first_valid_index(), X.px.last_valid_index()
        v7 = X.v.rolling(7, min_periods=6).mean()
        med = X.v.shift(7).rolling(180, min_periods=150).median()
        ev = (v7 < 0.15 * med) & (X.index >= first + pd.Timedelta(days=365)) & (X.index >= lo) & (X.index + 31 * D1 < hi) & X.px.notna()
        ts = X.index[ev.fillna(False).values]
        data[s] = (X, last)
        cand += [(t, s) for t in ts]
        normal = X.index[((v7 > 0.5 * med) & (v7 < 2 * med) & (X.index >= first + pd.Timedelta(days=365)) & (X.index >= lo)
                          & (X.index + 91 * D1 < hi)).fillna(False).values]
        if len(normal):
            placebo += [(t, s) for t in rng.choice(normal, size=min(3, len(normal)), replace=False)]
    C = pd.DataFrame(cand, columns=["d", "sym"])
    crowded = set(C.d.value_counts()[lambda x: x >= 5].index)
    rows, n_cl = [], 0
    for s, g in C.groupby("sym"):
        X, last = data[s]
        r = np.log(X.px).diff() - rb.reindex(X.index)
        prev = None
        for d in sorted(g.d):
            if prev is not None and d < prev + pd.Timedelta(days=90):
                continue
            prev = d
            if d in crowded:
                n_cl += 1
                continue
            w = r.loc[d + D1: d + 30 * D1]
            p0 = X.px.get(d)
            pe = X.px.loc[d + D1: d + 30 * D1].dropna()
            be = btc.px.get(pe.index[-1]) if len(pe) else np.nan
            rows.append(dict(d=d, sym=s, car30=float(w.sum()) if w.notna().any() else np.nan, truncated=bool(last < d + 30 * D1),
                             ends90=bool(last < d + 90 * D1 and last < hi - 2 * D1),
                             ab_simple=float(pe.iloc[-1] / p0 - 1 - (be / btc.px.get(d) - 1)) if len(pe) and p0 and np.isfinite(be) else np.nan,
                             perp=bool((perp_start(s, ho) or pd.Timestamp("2100-01-01", tz="UTC")) < d)))
    D = pd.DataFrame(rows)
    D.to_csv(ROOT / f"research/experiments/E106_{partition}_events.csv", index=False)
    P = pd.DataFrame(placebo, columns=["d", "sym"])
    p_end = np.mean([data[s][1] < d + 90 * D1 and data[s][1] < hi - 2 * D1 for d, s in zip(P.d, P.sym)]) if len(P) else np.nan
    res = {"partition": partition, "events": len(D), "excluded_cluster_days": n_cl, "symbols": int(D.sym.nunique()),
           "truncated_by_series_end": int(D.truncated.sum()), "primary_car30": dstat(D, "car30"),
           "with_perp": dstat(D[D.perp], "car30"), "no_perp": dstat(D[~D.perp], "car30"),
           "descriptive_simple_ab30": dstat(D, "ab_simple"),
           "series_ends_within_90d": dict(events=round(float(D.ends90.mean()), 3), placebo=round(float(p_end), 3), placebo_n=len(P))}
    res["by_year"] = {int(y): dstat(g, "car30") for y, g in D.groupby(D.d.dt.year)}
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E106_{partition}_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
