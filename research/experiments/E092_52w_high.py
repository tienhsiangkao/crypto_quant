"""E092 — H074: nearness to the 52-week high predicts next-month returns (spec: REGISTRY H074).

Also builds the monthly coin rows shared with E093 (H075, downside beta).
Reproduce: python -m research.experiments.E092_52w_high discovery|validation|holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E044_listing_drift import first_day
from research.experiments.E048_price_and_illiquidity import fm
from src.data.store import LOG
from src.data.xs_panel import build
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2019-01-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01"), "holdout": ("2025-01-01", "2026-11-01")}
COST = 0.0015


def _beta(y, x):
    v = x.var()
    return float(((x - x.mean()) * (y - y.mean())).sum() / (len(x) - 1) / v) if v > 0 else np.nan


def panel_rows(partition, note):
    out = ROOT / f"research/experiments/E092_{partition}_rows.csv"
    if out.exists():
        return pd.read_csv(out, parse_dates=["month"])
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_1h_all_universe\t{note}\n")
    X = build(top_n=200, rank_min=1, symbols="all", include_holdout=ho, hold_only_symbols=ho)
    R, U, P = X["R"], X["U"], X["P"]
    rb = R["BTCUSDT"]
    mkt = R.where(U).mean(axis=1)
    AB = R.sub(mkt, axis=0)
    months = list(pd.date_range(lo, hi, freq="MS", tz="UTC"))
    pairs = [(d, n) for d, n in zip(months[:-1], months[1:]) if n <= AB.index[-1]]
    first = {}
    rows = []
    for d, nxt in pairs:
        seg = AB.loc[(AB.index > d) & (AB.index <= nxt)]
        segr = R.loc[(R.index > d) & (R.index <= nxt)]
        p365 = P.loc[(P.index > d - pd.Timedelta(days=365)) & (P.index <= d)]
        r365 = R.loc[(R.index > d - pd.Timedelta(days=365)) & (R.index <= d - pd.Timedelta(days=30))]
        r180 = R.loc[(R.index > d - pd.Timedelta(days=180)) & (R.index <= d)]
        r30 = R.loc[(R.index > d - pd.Timedelta(days=30)) & (R.index <= d)]
        m30 = mkt.loc[r30.index]
        b180 = rb.loc[r180.index]
        for t in U.columns[U.loc[d]]:
            if seg[t].notna().mean() < 0.8:
                continue
            if t not in first:
                first[t] = first_day("spot", t, ho)
            row = dict(month=d, ticker=t, ret=float(seg[t].sum()), simple=float(np.expm1(segr[t].sum())),
                       logage=float(np.log(max((d - first[t]).days, 1))) if first[t] is not None else np.nan)
            pc = p365[t].dropna()
            row["ph"] = float(P.at[d, t] / pc.max()) if len(pc) >= 300 else np.nan
            row["mom12"] = float(r365[t].sum()) if r365[t].notna().sum() >= 250 else np.nan
            y = r30[t]
            ok = y.notna() & m30.notna()
            if ok.sum() >= 20:
                b = np.polyfit(m30[ok], y[ok], 1)
                row["ivol"] = float((y[ok] - np.polyval(b, m30[ok])).std())
            y, x = r180[t], b180
            ok = y.notna() & x.notna()
            if ok.sum() >= 120:
                y, x = y[ok], x[ok]
                dn, up = x < x.mean(), x >= x.mean()
                row["beta"] = _beta(y, x)
                if dn.sum() >= 40:
                    row["beta_dn"] = _beta(y[dn], x[dn])
                    row["beta_up"] = _beta(y[up], x[up])
            rows.append(row)
    D = pd.DataFrame(rows)
    D.to_csv(out, index=False)
    return D


def slope_stats(D, cols):
    b = fm(D.dropna(subset=cols), cols)
    return b, {c: dict(mean_pct=round(float(b[c].mean() * 100), 2), t=round(float(nw_tstat(b[c].values, 3)), 2)) for c in cols}


def book(D, col):
    net, prev = [], None
    for _, g in D.dropna(subset=[col]).groupby("month"):
        if len(g) < 20:
            continue
        q = g[col].rank(pct=True)
        L, S = g[q > 0.8], g[q <= 0.2]
        s = L.simple.mean() - S.simple.mean()
        w = {**{k: 1 / len(L) for k in L.ticker}, **{k: -1 / len(S) for k in S.ticker}}
        turn = sum(abs(w.get(k, 0) - (prev or {}).get(k, 0)) for k in set(w) | set(prev or {}))
        net.append(s - COST * turn)
        prev = w
    net = np.array(net)
    return dict(months=len(net), net_pct=round(float(net.mean() * 100), 2), t=round(float(nw_tstat(net, 3)), 2),
                sharpe=round(float(net.mean() / net.std(ddof=1) * np.sqrt(12)), 2),
                median_pct=round(float(np.median(net) * 100), 2), worst_pct=round(float(net.min() * 100), 1))


def run(partition="discovery"):
    D = panel_rows(partition, "H074 final holdout test (registry)")
    W = D.dropna(subset=["ph"])
    res = {"partition": partition, "months": int(W.month.nunique()), "coins_per_month": round(float(W.groupby("month").size().mean()), 1),
           "median_ph": round(float(W.ph.median()), 3),
           "corr_ph_mom12": round(float(W.groupby("month").apply(lambda g: g.ph.corr(g.mom12, method="spearman")).mean()), 3)}
    b, s = slope_stats(W, ["ph"])
    res["primary"] = s["ph"]
    res["by_year_pct"] = {int(y): round(float(g.mean() * 100), 2) for y, g in b.ph.groupby(b.index.year)}
    res["joint_ph_mom12_ivol_age"] = slope_stats(W, ["ph", "mom12", "ivol", "logage"])[1]
    res["book_top_minus_bottom_ph_simple"] = book(W, "ph")
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E092_{partition}_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


def run_b(partition="validation"):
    """H074b: PH conditional on past 12-month return, IVOL and log age (post-hoc; one validation test)."""
    cols = ["ph", "mom12", "ivol", "logage"]
    W = panel_rows(partition, "H074b final holdout test (registry)").dropna(subset=cols).copy()
    b, s = slope_stats(W, cols)
    res = {"partition": partition, "months": len(b), "primary_ph": s["ph"], "joint": s,
           "by_year_ph_pct": {int(y): round(float(x.mean() * 100), 2) for y, x in b.ph.groupby(b.index.year)},
           "ph_alone": slope_stats(W, ["ph"])[1]["ph"]}
    parts = []
    for _, g in W.groupby("month"):
        rk = {c: g[c].rank(pct=True) for c in cols}
        X = np.column_stack([np.ones(len(g))] + [rk[c] for c in cols[1:]])
        parts.append(rk["ph"] - X @ np.linalg.lstsq(X, rk["ph"].values, rcond=None)[0])
    W["ph_resid"] = pd.concat(parts)
    res["book_resid_ph_simple"] = book(W, "ph_resid")
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E092b_{partition}_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[2] == "b":
        run_b(sys.argv[1])
    else:
        run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
