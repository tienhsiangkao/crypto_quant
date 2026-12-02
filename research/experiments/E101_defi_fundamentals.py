"""E101 — H084 TVL growth, H085 fee growth, H086 fees-to-price vs own history (spec: REGISTRY H084-H086).

Reproduce: python -m research.experiments.E101_defi_fundamentals discovery|validation|holdout [H084|H085|H086|all]
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E044_listing_drift import first_day
from src.data.store import HOLD, LOG, PROC
from src.data.xs_panel import build
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2021-01-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01"), "holdout": ("2025-01-01", "2026-11-01")}
COST = 0.0015
MINN = 15
SIG = {"H084": "tvlg", "H085": "feeg", "H086": "cheap"}


def fundamentals(ho):
    F = pd.read_parquet(PROC / "defillama_fundamentals_daily.parquet")
    if ho:
        F = pd.concat([F, pd.read_parquet(HOLD / "defillama_fundamentals_daily.parquet")])
    F["date"] = pd.to_datetime(F.date, utc=True)
    F["sym"] = F.symbol + "USDT"
    idx = pd.date_range(F.date.min(), F.date.max(), freq="1D", tz="UTC")
    T = F.pivot_table(index="date", columns="sym", values="tvl").reindex(idx)
    Fe = F.pivot_table(index="date", columns="sym", values="fees").reindex(idx)
    cols = T.columns.union(Fe.columns)
    return T.reindex(columns=cols), Fe.reindex(columns=cols)


def fm(D, cols):
    out = []
    for m, g in D.groupby("month"):
        if len(g) < MINN:
            continue
        X = np.column_stack([(g[c].rank(pct=True) - 0.5) - (g[c].rank(pct=True) - 0.5).mean() for c in cols])
        b = np.linalg.lstsq(X, g.ret.values - g.ret.mean(), rcond=None)[0]
        out.append((m, *b))
    b = pd.DataFrame(out, columns=["month", *cols]).set_index("month")
    return b, {c: dict(mean_pct=round(float(b[c].mean() * 100), 2), t=round(float(nw_tstat(b[c].values, 3)), 2)) for c in cols}


def book(D, col):
    net, prev = [], None
    for _, g in D.groupby("month"):
        if len(g) < MINN:
            continue
        q = g[col].rank(pct=True)
        L, S = g[q > 2 / 3], g[q <= 1 / 3]
        w = {**{k: 1 / len(L) for k in L.ticker}, **{k: -1 / len(S) for k in S.ticker}}
        turn = sum(abs(w.get(k, 0) - (prev or {}).get(k, 0)) for k in set(w) | set(prev or {}))
        net.append(L.simple.mean() - S.simple.mean() - COST * turn)
        prev = w
    net = np.array(net)
    return dict(months=len(net), net_pct=round(float(net.mean() * 100), 2), t=round(float(nw_tstat(net, 3)), 2),
                sharpe=round(float(net.mean() / net.std(ddof=1) * np.sqrt(12)), 2), median_pct=round(float(np.median(net) * 100), 2),
                worst_pct=round(float(net.min() * 100), 1))


def rows(partition, which):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_1h_all_universe + defillama_fundamentals_daily\t{which} final holdout test (registry)\n")
    X = build(top_n=200, rank_min=1, symbols="all", include_holdout=ho, hold_only_symbols=ho)
    R, U, P = X["R"], X["U"], X["P"]
    T, Fe = fundamentals(ho)
    fs = Fe.rolling(30, min_periods=25).sum()
    q = np.log(fs.shift(2).reindex(P.index).where(lambda x: x > 0) / P.reindex(columns=fs.columns))
    qbar = q.rolling(365, min_periods=300).mean().shift(1)
    cheap = q - qbar
    mkt = R.where(U).mean(axis=1)
    AB = R.sub(mkt, axis=0)
    months = list(pd.date_range(lo, hi, freq="MS", tz="UTC"))
    out, first = [], {}
    for d, nxt in zip(months[:-1], months[1:]):
        if nxt > AB.index[-1]:
            continue
        seg = AB.loc[(AB.index > d) & (AB.index <= nxt)]
        segr = R.loc[(R.index > d) & (R.index <= nxt)]
        r30 = R.loc[(R.index > d - pd.Timedelta(days=30)) & (R.index <= d)]
        m30 = mkt.loc[r30.index]
        a, b, c = d - pd.Timedelta(days=2), d - pd.Timedelta(days=32), d - pd.Timedelta(days=62)
        for t in U.columns[U.loc[d]]:
            if t not in T.columns or seg[t].notna().mean() < 0.8:
                continue
            row = dict(month=d, ticker=t, ret=float(seg[t].sum()), simple=float(np.expm1(segr[t].sum())), mom1=float(r30[t].sum()))
            tv0, tv1 = T[t].get(a, np.nan), T[t].get(b, np.nan)
            row["tvlg"] = float(np.log(tv0 / tv1)) if tv0 >= 1e6 and tv1 > 0 else np.nan
            f1 = Fe[t].loc[(Fe.index > b) & (Fe.index <= a)]
            f2 = Fe[t].loc[(Fe.index > c) & (Fe.index <= b)]
            ok = f1.notna().sum() >= 25 and f2.notna().sum() >= 25 and f1.sum() > 1e4 and f2.sum() > 1e4
            row["feeg"] = float(np.log(f1.sum() / f2.sum())) if ok else np.nan
            row["cheap"] = float(cheap[t].get(d, np.nan)) if t in cheap.columns else np.nan
            y, ok2 = r30[t], r30[t].notna() & m30.notna()
            if ok2.sum() >= 20:
                bb = np.polyfit(m30[ok2], y[ok2], 1)
                row["ivol"] = float((y[ok2] - np.polyval(bb, m30[ok2])).std())
            if t not in first:
                first[t] = first_day("spot", t, ho)
            row["logage"] = float(np.log(max((d - first[t]).days, 1))) if first[t] is not None else np.nan
            out.append(row)
    return pd.DataFrame(out)


def run(partition="discovery", which="all"):
    D = rows(partition, which)
    res = {"partition": partition}
    for h, c in SIG.items():
        if which not in ("all", h):
            continue
        W = D.dropna(subset=[c, "ivol", "logage"])
        n = W.groupby("month").size()
        if (n >= MINN).sum() < 6:
            res[h] = {"months_ge15": int((n >= MINN).sum()), "coins_per_month_median": float(n.median()), "verdict": "insufficient coverage (< 6 months with >= 15 coins)"}
            continue
        b, s = fm(W, [c])
        r = {"months_ge15": int((n >= MINN).sum()), "coins_per_month_median": float(n.median()), "primary": s[c],
             "by_year_pct": {int(y): round(float(x.mean() * 100), 2) for y, x in b[c].groupby(pd.DatetimeIndex(b.index).year)} if len(b) else {},
             "joint_mom1_ivol_age": fm(W, [c, "mom1", "ivol", "logage"])[1], "book_tercile_simple": book(W, c),
             "corr_with_mom1": round(float(W.groupby("month").apply(lambda g: g[c].corr(g.mom1, method="spearman"), include_groups=False).mean()), 3)}
        res[h] = r
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E101_{partition}_{which}_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery", sys.argv[2] if len(sys.argv) > 2 else "all")
