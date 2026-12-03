"""E128 — H115: do tokens of hacked DeFi protocols keep falling after the hack? (spec: REGISTRY H115).

Events: data/raw/defillama/hacks/hack_events.csv (scripts/fetch_defillama_hacks.py).
Reproduce: python -m research.experiments.E128_hack_drift discovery|validation|holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E044_listing_drift import PERP_MAP
from research.experiments.E109_coinbase_listing import daily_close
from src.data.store import HOLD, LOG, PROC
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2017-01-01", "2022-11-30"), "validation": ("2023-01-01", "2024-11-30"), "holdout": ("2025-01-01", "2026-09-30")}
GATE = {"discovery": -2.0, "validation": -2.0, "holdout": -1.65}   # validation -2.0 per H115v (validation-only)
D1 = pd.Timedelta(days=1)


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot/um 1h (hacked-protocol tokens)\tH115 final holdout test (registry)\n")
    E = pd.read_csv(ROOT / "data/raw/defillama/hacks/hack_events.csv")
    E["d0"] = pd.to_datetime(E.date, utc=True)
    keep, last = [], {}
    for r in E.sort_values("d0").itertuples():
        if r.base in last and r.d0 - last[r.base] < 30 * D1:
            continue
        last[r.base] = r.d0
        keep.append(r.Index)
    E = E.loc[keep]
    btc = daily_close("spot_BTCUSDT_1h.parquet", ho)
    rows, skipped = [], []
    for r in E.itertuples():
        if not (lo <= r.d0 <= hi):
            continue
        sym = f"{r.base}USDT"
        c = daily_close(f"spot_{sym}_1h.parquet", ho)
        t = {k: r.d0 + (k + 1) * D1 for k in (-1, 0, 1, 5, 30)}
        if c is None or c.index[0] > r.d0 - 60 * D1 or not all(np.isfinite(c.get(t[k], np.nan)) for k in (1, 30)):
            skipped.append(r.base)
            continue
        p = {k: c.get(v, np.nan) for k, v in t.items()}
        q = {k: btc.get(v, np.nan) for k, v in t.items()}
        lr = lambda a, z: float(np.log(p[z] / p[a]) - np.log(q[z] / q[a])) if np.isfinite(p[a]) and np.isfinite(p[z]) else np.nan
        row = dict(sym=sym, d0=r.d0, amount=r.amount, name=r.name, car=lr(1, 30), day0=lr(-1, 0), day1=lr(0, 1), car_2_5=lr(1, 5))
        perp = PERP_MAP.get(sym)
        pk = daily_close(f"um_{perp}_1h.parquet", ho) if perp else None
        if pk is not None and t[1] in pk.index and t[30] in pk.index and np.isfinite(pk[t[1]]) and np.isfinite(pk[t[30]]):
            fparts = [pd.read_parquet(x / f"um_{perp}_funding.parquet").funding_rate for x in ((PROC, HOLD) if ho else (PROC,))
                      if (x / f"um_{perp}_funding.parquet").exists()]
            fr = pd.concat(fparts) if fparts else pd.Series(dtype=float)
            fund = float(fr[(fr.index > t[1]) & (fr.index <= t[30])].sum())
            row["short_net"] = -(pk[t[30]] / pk[t[1]] - 1) + (q[30] / q[1] - 1) + fund - 0.003
        rows.append(row)
    D = pd.DataFrame(rows)
    D.to_csv(ROOT / f"research/experiments/E128_{partition}_events.csv", index=False)

    def st(col, X=None):
        X = D if X is None else X
        x = X.groupby(X.d0)[col].mean().dropna()
        return dict(events=int(X[col].notna().sum()), days=len(x), mean_pct=round(float(X[col].mean() * 100), 2),
                    median_pct=round(float(X[col].median() * 100), 2), share_neg=round(float((X[col] < 0).mean()), 3),
                    t=round(float(nw_tstat(x.values, 5)), 2) if len(x) > 5 else None)
    res = {"partition": partition, "events": len(D), "skipped": sorted(set(skipped))}
    if len(D):
        big = D.amount >= D.amount.median()
        res.update(primary_car_2_30=st("car"), day0=st("day0"), day1=st("day1"), car_2_5=st("car_2_5"),
                   large_hacks=st("car", D[big]), small_hacks=st("car", D[~big]),
                   events_list=[f"{s[:-4]} {d:%Y-%m-%d} ${a / 1e6:.0f}M {c * 100:+.0f}%" for s, d, a, c in zip(D.sym, D.d0, D.amount, D.car)])
        if "short_net" in D:
            s = D.short_net.dropna()
            res["perp_short_2_30"] = dict(n=len(s), mean_pct=round(float(s.mean() * 100), 2), median_pct=round(float(s.median() * 100), 2),
                                          worst_pct=round(float(s.min() * 100), 1), hit=round(float((s > 0).mean()), 3)) if len(s) else {"n": 0}
    if len(D) < 10:
        res["verdict"] = "inconclusive (< 10 events): prospective, holdout not read"
    else:
        pc = res["primary_car_2_30"]
        res["pass"] = bool(pc["mean_pct"] < 0 and pc["t"] is not None and pc["t"] <= GATE[partition])
    print(json.dumps(res, indent=1, default=str))
    (ROOT / f"research/experiments/E128_{partition}_results.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
