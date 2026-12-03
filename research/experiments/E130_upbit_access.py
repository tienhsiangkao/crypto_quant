"""E130 — H117: do coins with an Upbit KRW market underperform the rest of the top 200? (spec: REGISTRY H117).

Reproduce: python -m research.experiments.E130_upbit_access discovery|validation|holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E044_listing_drift import first_day
from research.experiments.E101_defi_fundamentals import fm
from src.data.store import LOG
from src.data.xs_panel import build
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2019-01-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01"), "holdout": ("2025-01-01", "2026-11-01")}
MING, COST = 15, 0.0015


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_1h_all_universe + upbit first days\tH117 final holdout test (registry)\n")
    up = {}
    for x in (ROOT / "data/raw/upbit/upbit_krw_first_day.txt").read_text(encoding="utf-8").strip().split(","):
        b, d = x.split(":")
        up[f"{b}USDT"] = pd.Timestamp("2017-09-01", tz="UTC") if d == "pre2018" else pd.Timestamp(d, tz="UTC")
    X = build(top_n=200, rank_min=1, symbols="all", include_holdout=ho, hold_only_symbols=ho)
    R, U = X["R"], X["U"]
    mkt = R.where(U).mean(axis=1)
    AB = R.sub(mkt, axis=0)
    months = list(pd.date_range(lo, hi, freq="MS", tz="UTC"))
    rows, first = [], {}
    for d, nxt in zip(months[:-1], months[1:]):
        if nxt > AB.index[-1]:
            continue
        seg, segr = AB.loc[(AB.index > d) & (AB.index <= nxt)], R.loc[(R.index > d) & (R.index <= nxt)]
        r30 = R.loc[(R.index > d - pd.Timedelta(days=30)) & (R.index <= d)]
        m30 = mkt.loc[r30.index]
        for t in U.columns[U.loc[d]]:
            if seg[t].notna().mean() < 0.8:
                continue
            k = 1.0 if t in up and up[t] <= d - pd.Timedelta(days=30) else 0.0
            row = dict(month=d, ticker=t, ret=float(seg[t].sum()), simple=float(np.expm1(segr[t].sum())), K=k, mom1=float(r30[t].sum()))
            y, ok = r30[t], r30[t].notna() & m30.notna()
            if ok.sum() >= 20:
                bb = np.polyfit(m30[ok], y[ok], 1)
                row["ivol"] = float((y[ok] - np.polyval(bb, m30[ok])).std())
            if t not in first:
                first[t] = first_day("spot", t, ho)
            row["logage"] = float(np.log(max((d - first[t]).days, 1))) if first[t] is not None else np.nan
            rows.append(row)
    D = pd.DataFrame(rows)
    out, books, prev = [], [], None
    for m, g in D.groupby("month"):
        n1, n0 = int(g.K.sum()), int((1 - g.K).sum())
        if n1 < MING or n0 < MING:
            continue
        out.append((m, g.loc[g.K == 1, "ret"].mean() - g.loc[g.K == 0, "ret"].mean(), n1, n0))
        L, S = g[g.K == 0], g[g.K == 1]
        w = {**{k: 1 / len(L) for k in L.ticker}, **{k: -1 / len(S) for k in S.ticker}}
        turn = sum(abs(w.get(k, 0) - (prev or {}).get(k, 0)) for k in set(w) | set(prev or {}))
        books.append(L.simple.mean() - S.simple.mean() - COST * turn)
        prev = w
    O = pd.DataFrame(out, columns=["month", "diff", "n_up", "n_other"]).set_index("month")
    res = {"partition": partition, "months": len(O), "n_upbit_median": float(O.n_up.median()) if len(O) else 0,
           "n_other_median": float(O.n_other.median()) if len(O) else 0}
    if len(O) >= 6:
        res["primary_upbit_minus_other"] = dict(mean_pct=round(float(O["diff"].mean() * 100), 2), t=round(float(nw_tstat(O["diff"].values, 3)), 2))
        res["by_year_pct"] = {int(y): round(float(x.mean() * 100), 2) for y, x in O["diff"].groupby(pd.DatetimeIndex(O.index).year)}
        W = D[D.month.isin(O.index)].dropna(subset=["ivol", "logage"])
        res["joint_K_age_ivol_mom1"] = fm(W, ["K", "logage", "ivol", "mom1"])[1]
        b = np.array(books)
        res["book_other_minus_upbit_simple"] = dict(months=len(b), mean_pct=round(float(b.mean() * 100), 2), t=round(float(nw_tstat(b, 3)), 2),
                                                    sharpe=round(float(b.mean() / b.std(ddof=1) * np.sqrt(12)), 2))
        p = res["primary_upbit_minus_other"]
        res["pass"] = bool(p["mean_pct"] < 0 and p["t"] <= (-2.0 if partition == "discovery" else -1.65))
    else:
        res["verdict"] = "insufficient months"
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E130_{partition}_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
