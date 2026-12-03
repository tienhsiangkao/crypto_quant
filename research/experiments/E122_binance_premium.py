"""E122 — H109: coins trading above their multi-venue index on Binance spot underperform next week (spec: REGISTRY H109).

Data: data/{processed,holdout}/um_index_1d.parquet (scripts/fetch_index_klines.py) + xs_panel spot closes.
Reproduce: python -m research.experiments.E122_binance_premium discovery|validation|holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E044_listing_drift import PERP_MAP
from src.data.store import HOLD, LOG, PROC
from src.data.xs_panel import build
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2020-07-06", "2023-01-01"), "validation": ("2023-01-02", "2025-01-01"), "holdout": ("2025-01-06", "2026-11-01")}
MINN, COST = 20, 0.002


def fmslope(g, col):
    x = g[col].rank(pct=True) - 0.5
    x = x - x.mean()
    return float(np.linalg.lstsq(x.values[:, None], g.ret.values - g.ret.mean(), rcond=None)[0][0])


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_1h_all_universe + um_index_1d\tH109 final holdout test (registry)\n")
    X = build(top_n=200, rank_min=1, symbols="all", include_holdout=ho, hold_only_symbols=ho)
    P, U = X["P"], X["U"]
    I = pd.read_parquet(PROC / "um_index_1d.parquet")
    if ho:
        I = pd.concat([I, pd.read_parquet(HOLD / "um_index_1d.parquet")])
    inv = {v: k for k, v in PERP_MAP.items()}
    I["sym"] = I.perp.map(lambda p: inv.get(p, p))
    IX = I.drop_duplicates(["sym", "date"]).pivot(index="date", columns="sym", values="index_close").reindex(P.index)
    cols = [c for c in IX.columns if c in P.columns]
    BP = np.log(P[cols] / IX[cols])
    BP = BP.where(BP.abs() <= 0.10)
    med = BP.rolling(30, min_periods=20).median().shift(1)
    ABP = BP - med
    lp = np.log(P)
    weeks = pd.date_range(lo, hi, freq="W-MON", tz="UTC")
    bw, braw, b1, books, prev, years = [], [], [], [], None, []
    nper = []
    for t in weeks:
        nxt = t + pd.Timedelta(days=7)
        if nxt > P.index[-1]:
            continue
        u = [c for c in cols if U.at[t, c]] if t in U.index else []
        g = pd.DataFrame({"abp": ABP.loc[t, u], "bp": BP.loc[t, u], "ret": lp.loc[nxt, u] - lp.loc[t, u],
                          "r1": lp.loc[t + pd.Timedelta(days=1), u] - lp.loc[t, u],
                          "simple": P.loc[nxt, u] / P.loc[t, u] - 1}).dropna()
        if len(g) < MINN:
            continue
        nper.append(len(g))
        bw.append(fmslope(g, "abp"))
        braw.append(fmslope(g, "bp"))
        g1 = g.assign(ret=g.r1)
        b1.append(fmslope(g1, "abp"))
        years.append(t.year)
        q = g.abp.rank(pct=True)
        L, S = g[q <= 0.2], g[q > 0.8]                              # prediction: low premium beats high premium
        w = {**{k: 1 / len(L) for k in L.index}, **{k: -1 / len(S) for k in S.index}}
        turn = sum(abs(w.get(k, 0) - (prev or {}).get(k, 0)) for k in set(w) | set(prev or {}))
        books.append(L.simple.mean() - S.simple.mean() - COST * turn)
        prev = w
    bw, books = np.array(bw), np.array(books)
    st = lambda a, lag: dict(weeks=len(a), mean_bp=round(float(np.mean(a) * 1e4), 1), t=round(float(nw_tstat(np.array(a), lag)), 2))
    res = {"partition": partition, "weeks": len(bw), "coins_per_week_median": float(np.median(nper)) if nper else 0,
           "bp_abs_median_bp": round(float(BP.abs().stack().median() * 1e4), 1),
           "primary": st(bw, 4), "raw_bp": st(braw, 4), "next_day": st(b1, 4),
           "by_year_bp": {int(y): round(float(np.mean(bw[np.array(years) == y]) * 1e4), 1) for y in sorted(set(years))},
           "book_low_minus_high_quintile_simple": dict(weeks=len(books), mean_pct=round(float(books.mean() * 100), 3),
                                                       t=round(float(nw_tstat(books, 4)), 2),
                                                       sharpe=round(float(books.mean() / books.std(ddof=1) * np.sqrt(52)), 2))}
    res["pass"] = bool(res["primary"]["mean_bp"] < 0 and res["primary"]["t"] <= (-2.0 if partition == "discovery" else -1.65))
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E122_{partition}_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
