"""E109 — H096: coins already on Binance fade after they start trading on Coinbase (spec: REGISTRY H096).

Listing dates: data/raw/coinbase/coinbase_usd_first_day.txt ("BASE:YYYY-MM-DD,..."; first daily candle on Coinbase Exchange).
Reproduce: python -m research.experiments.E109_coinbase_listing discovery|validation|holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E044_listing_drift import PERP_MAP
from src.data.store import HOLD, LOG, PROC
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2017-01-01", "2022-11-30"), "validation": ("2023-01-01", "2024-11-30"), "holdout": ("2025-01-01", "2026-09-30")}
D1 = pd.Timedelta(days=1)


def daily_close(name, ho):
    parts = [pd.read_parquet(r / name, columns=["close"]).close for r in ((PROC, HOLD) if ho else (PROC,)) if (r / name).exists()]
    if not parts:
        return None
    c = pd.concat(parts)
    c = c[~c.index.duplicated()].sort_index()
    c.index = c.index + pd.Timedelta(hours=1)
    return c


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_*_1h + um_*_1h/funding (Coinbase-listed coins)\tH096 final holdout test (registry)\n")
    pairs = [x.split(":") for x in (ROOT / "data/raw/coinbase/coinbase_usd_first_day.txt").read_text(encoding="utf-8").strip().split(",")]
    first = {b: pd.Timestamp(d, tz="UTC") for b, d in pairs if d != "NA"}
    btc = daily_close("spot_BTCUSDT_1h.parquet", ho)
    rows, skipped = [], 0
    for b, d0 in sorted(first.items(), key=lambda x: x[1]):
        if not (lo <= d0 <= hi):
            continue
        sym = f"{b}USDT"
        c = daily_close(f"spot_{sym}_1h.parquet", ho)
        if c is None or c.index[0] > d0 - 60 * D1:
            skipped += 1
            continue
        t = {k: d0 + (k + 1) * D1 for k in (-11, 0, 5, 30)}       # close of day k = price at d0 + (k+1) days 00:00
        p = {k: c.get(v, np.nan) for k, v in t.items()}
        q = {k: btc.get(v, np.nan) for k, v in t.items()}
        if not (np.isfinite(p[0]) and np.isfinite(p[30])):
            skipped += 1
            continue
        lr = lambda a, z: float(np.log(p[z] / p[a]) - np.log(q[z] / q[a]))
        row = dict(sym=sym, d0=d0, car30=lr(0, 30), car5=lr(0, 5) if np.isfinite(p[5]) else np.nan,
                   runup=lr(-11, 0) if np.isfinite(p[-11]) else np.nan,
                   ab_simple=float(p[30] / p[0] - 1 - (q[30] / q[0] - 1)))
        perp = PERP_MAP.get(sym)
        pk = daily_close(f"um_{perp}_1h.parquet", ho) if perp else None
        if pk is not None and pk.index[0] < d0 and t[0] in pk.index and t[30] in pk.index:
            fparts = [pd.read_parquet(r / f"um_{perp}_funding.parquet").funding_rate for r in ((PROC, HOLD) if ho else (PROC,))
                      if (r / f"um_{perp}_funding.parquet").exists()]
            fr = pd.concat(fparts) if fparts else pd.Series(dtype=float)
            fund = float(fr[(fr.index > t[0]) & (fr.index <= t[30])].sum())
            row["short_net"] = -(pk[t[30]] / pk[t[0]] - 1) + (q[30] / q[0] - 1) + fund - 0.003
        rows.append(row)
    D = pd.DataFrame(rows)
    D.to_csv(ROOT / f"research/experiments/E109_{partition}_events.csv", index=False)

    def st(col, sub=None):
        X = D if sub is None else D[sub]
        x = X.groupby(X.d0)[col].mean().dropna()
        return dict(events=int(X[col].notna().sum()), days=len(x), mean_pct=round(float(X[col].mean() * 100), 2),
                    median_pct=round(float(X[col].median() * 100), 2), share_neg=round(float((X[col] < 0).mean()), 3),
                    t=round(float(nw_tstat(x.values, 5)), 2) if len(x) > 5 else None)
    res = {"partition": partition, "events": len(D), "skipped": skipped, "primary_car30": st("car30"), "car_1_5": st("car5"),
           "runup_m10_0": st("runup"), "descriptive_simple_ab30": st("ab_simple")}
    if "short_net" in D:
        s = D.short_net.dropna()
        res["perp_short"] = dict(n=len(s), mean_pct=round(float(s.mean() * 100), 2), median_pct=round(float(s.median() * 100), 2),
                                 worst_pct=round(float(s.min() * 100), 1), hit=round(float((s > 0).mean()), 3),
                                 t=round(float(s.mean() / s.std(ddof=1) * np.sqrt(len(s))), 2) if len(s) > 2 else None)
    res["by_year"] = {int(y): dict(n=len(g), mean_pct=round(float(g.car30.mean() * 100), 2)) for y, g in D.groupby(D.d0.dt.year)}
    print(json.dumps(res, indent=1, default=str))
    (ROOT / f"research/experiments/E109_{partition}_results.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
