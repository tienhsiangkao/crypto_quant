"""E102 — H087 average trade size (retail clientele) and H088 change in average trade size (spec: REGISTRY H087, H088).

Reproduce: python -m research.experiments.E102_trade_size discovery|validation|holdout [H087|H088|all]
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E044_listing_drift import first_day
from research.experiments.E048_price_and_illiquidity import fm
from src.data.store import HOLD, LOG, PROC
from src.data.xs_panel import build
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2019-01-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01"), "holdout": ("2025-01-01", "2026-11-01")}
COST = 0.0015


def daily_qv_trades(symbols, ho):
    Q, N = {}, {}
    for s in symbols:
        parts = [pd.read_parquet(r / f"spot_{s}_1h.parquet", columns=["quote_volume", "n_trades"]) for r in ((PROC, HOLD) if ho else (PROC,))
                 if (r / f"spot_{s}_1h.parquet").exists()]
        if not parts:
            continue
        k = pd.concat(parts)
        k = k[~k.index.duplicated()]
        d = k.resample("1D").sum(min_count=1)
        d.index = d.index + pd.Timedelta(days=1)          # value at d = the day ending at d 00:00
        Q[s], N[s] = d.quote_volume, d.n_trades
    return pd.DataFrame(Q), pd.DataFrame(N)


def stats_of(b, c):
    return dict(mean_pct=round(float(b[c].mean() * 100), 2), t=round(float(nw_tstat(b[c].values, 3)), 2))


def book(D, col):
    net, prev = [], None
    for _, g in D.dropna(subset=[col]).groupby("month"):
        if len(g) < 20:
            continue
        q = g[col].rank(pct=True)
        L, S = g[q > 0.8], g[q <= 0.2]
        w = {**{k: 1 / len(L) for k in L.ticker}, **{k: -1 / len(S) for k in S.ticker}}
        turn = sum(abs(w.get(k, 0) - (prev or {}).get(k, 0)) for k in set(w) | set(prev or {}))
        net.append(L.simple.mean() - S.simple.mean() - COST * turn)
        prev = w
    net = np.array(net)
    return dict(months=len(net), net_pct=round(float(net.mean() * 100), 2), t=round(float(nw_tstat(net, 3)), 2),
                sharpe=round(float(net.mean() / net.std(ddof=1) * np.sqrt(12)), 2), median_pct=round(float(np.median(net) * 100), 2),
                worst_pct=round(float(net.min() * 100), 1))


def run(partition="discovery", which="all"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_1h_all_universe (quote_volume, n_trades)\t{which} final holdout test (registry)\n")
    X = build(top_n=200, rank_min=1, symbols="all", include_holdout=ho, hold_only_symbols=ho)
    R, U = X["R"], X["U"]
    Q, N = daily_qv_trades([c for c in U.columns if U[c].any()], ho)
    Q, N = Q.reindex(R.index), N.reindex(R.index)
    mkt = R.where(U).mean(axis=1)
    AB = R.sub(mkt, axis=0)
    months = list(pd.date_range(lo, hi, freq="MS", tz="UTC"))
    rows, first = [], {}
    for d, nxt in zip(months[:-1], months[1:]):
        if nxt > AB.index[-1]:
            continue
        seg, segr = AB.loc[(AB.index > d) & (AB.index <= nxt)], R.loc[(R.index > d) & (R.index <= nxt)]
        w1 = (R.index > d - pd.Timedelta(days=30)) & (R.index <= d)
        w0 = (R.index > d - pd.Timedelta(days=120)) & (R.index <= d - pd.Timedelta(days=30))
        q1, n1, q0, n0 = Q.loc[w1].sum(min_count=20), N.loc[w1].sum(min_count=20), Q.loc[w0].sum(min_count=60), N.loc[w0].sum(min_count=60)
        r30, m30 = R.loc[w1], mkt.loc[w1]
        for t in U.columns[U.loc[d]]:
            if t not in Q.columns or seg[t].notna().mean() < 0.8 or not (n1[t] > 0 and q1[t] > 0):
                continue
            row = dict(month=d, ticker=t, ret=float(seg[t].sum()), simple=float(np.expm1(segr[t].sum())), mom1=float(r30[t].sum()),
                       lats=float(np.log(q1[t] / n1[t])), lvol=float(np.log(q1[t])),
                       dats=float(np.log(q1[t] / n1[t]) - np.log(q0[t] / n0[t])) if n0[t] > 0 and q0[t] > 0 else np.nan,
                       dvol=float(np.log(q1[t] / 30) - np.log(q0[t] / 90)) if q0[t] > 0 else np.nan)
            y, ok = r30[t], r30[t].notna() & m30.notna()
            if ok.sum() >= 20:
                bb = np.polyfit(m30[ok], y[ok], 1)
                row["ivol"] = float((y[ok] - np.polyval(bb, m30[ok])).std())
            if t not in first:
                first[t] = first_day("spot", t, ho)
            row["logage"] = float(np.log(max((d - first[t]).days, 1))) if first[t] is not None else np.nan
            rows.append(row)
    D = pd.DataFrame(rows)
    res = {"partition": partition, "months": int(D.month.nunique()), "coins_per_month": round(float(D.groupby("month").size().mean()), 1),
           "median_ats_usd": round(float(np.exp(D.lats.median())), 1),
           "corr_lats_lvol": round(float(D.groupby("month").apply(lambda g: g.lats.corr(g.lvol, method="spearman"), include_groups=False).mean()), 3)}
    if which in ("all", "H087"):
        W = D.dropna(subset=["lats", "lvol", "ivol", "logage"]).copy()
        b = fm(W, ["lats", "lvol"])
        parts = []
        for _, g in W.groupby("month"):
            ra, rv = g.lats.rank(pct=True), g.lvol.rank(pct=True)
            Xm = np.column_stack([np.ones(len(g)), rv])
            parts.append(ra - Xm @ np.linalg.lstsq(Xm, ra.values, rcond=None)[0])
        W["ats_resid"] = pd.concat(parts)
        res["H087"] = {"primary_joint_with_volume": stats_of(b, "lats"), "volume_in_primary": stats_of(b, "lvol"),
                       "by_year_pct": {int(y): round(float(x.mean() * 100), 2) for y, x in b.lats.groupby(pd.DatetimeIndex(b.index).year)},
                       "ats_alone": stats_of(fm(W, ["lats"]), "lats"),
                       "joint_full": {c: stats_of(bj, c) for bj in [fm(W, ["lats", "lvol", "ivol", "logage", "mom1"])] for c in bj.columns},
                       "book_resid_ats_simple": book(W, "ats_resid")}
    if which in ("all", "H088"):
        W = D.dropna(subset=["dats", "dvol", "ivol", "logage"])
        b = fm(W, ["dats"])
        res["H088"] = {"primary": stats_of(b, "dats"),
                       "by_year_pct": {int(y): round(float(x.mean() * 100), 2) for y, x in b.dats.groupby(pd.DatetimeIndex(b.index).year)},
                       "joint_full": {c: stats_of(bj, c) for bj in [fm(W, ["dats", "dvol", "ivol", "logage", "mom1"])] for c in bj.columns},
                       "book_quintile_simple": book(W, "dats")}
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E102_{partition}_{which}_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery", sys.argv[2] if len(sys.argv) > 2 else "all")
