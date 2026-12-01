"""E069 — amendment A2: age / IVOL / composite factor books in SIMPLE returns (what a long-short book earns).

Reproduce: python -m research.experiments.E069_simple_return_books discovery|validation
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E044_listing_drift import first_day
from research.experiments.E048_price_and_illiquidity import fm
from src.data.xs_panel import build
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2019-07-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01")}
COST = 0.0015


def rows_for(X, lo, hi):
    R, U, P = X["R"], X["U"], X["P"]
    mkt = R.where(U).mean(axis=1)
    AB = R.sub(mkt, axis=0)
    months = list(pd.date_range(lo, hi, freq="MS", tz="UTC"))
    first = {}
    rows = []
    for d, nxt in zip(months[:-1], months[1:]):
        if nxt > AB.index[-1]:
            continue
        seg = AB.loc[(AB.index > d) & (AB.index <= nxt)]
        past = R.loc[(R.index > d - pd.Timedelta(days=30)) & (R.index <= d)]
        m = mkt.loc[past.index]
        for t in U.columns[U.loc[d]]:
            if t not in first:
                first[t] = first_day("spot", t, False)
            y = past[t]
            ok = y.notna() & m.notna()
            if ok.sum() < 20 or first[t] is None or seg[t].notna().mean() < 0.8 or not np.isfinite(P.at[d, t]):
                continue
            b = np.polyfit(m[ok], y[ok], 1)
            # compound the panel's daily returns (skips listing gaps and token redenominations, e.g. COCOS 2021-01, SUN 2021-06,
            # which a raw P[end]/P[start] ratio turns into x1,710 / -99.9%); fix logged in REGISTRY A2 before any rerun
            simple = float(np.expm1(R[t].loc[(R.index > d) & (R.index <= nxt)].sum()))
            rows.append(dict(month=d, ticker=t, ret=float(seg[t].sum()), simple=simple,
                             ivol=float((y[ok] - np.polyval(b, m[ok])).std()), logage=float(np.log(max((d - first[t]).days, 1)))))
    D = pd.DataFrame(rows)
    D["comp"] = D.groupby("month").logage.rank(pct=True) + D.groupby("month").ivol.rank(pct=True, ascending=False)
    D["negivol"] = -D.ivol
    return D


def book(D, col, ret):
    sp, net, prev = [], [], None
    for _, g in D.groupby("month"):
        if len(g) < 20:
            continue
        q = g[col].rank(pct=True)
        L, S = g[q > 0.8], g[q <= 0.2]
        s = L[ret].mean() - S[ret].mean()
        w = {**{k: 1 / len(L) for k in L.ticker}, **{k: -1 / len(S) for k in S.ticker}}
        turn = sum(abs(w.get(k, 0) - (prev or {}).get(k, 0)) for k in set(w) | set(prev or {}))
        sp.append(s)
        net.append(s - COST * turn)
        prev = w
    net = np.array(net)
    return dict(net_pct=round(float(net.mean() * 100), 2), t=round(float(nw_tstat(net, 3)), 2),
                sharpe=round(float(net.mean() / net.std(ddof=1) * np.sqrt(12)), 2), worst_pct=round(float(net.min() * 100), 1),
                median_pct=round(float(np.median(net) * 100), 2))


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    res = {"partition": partition}
    for uni, n in (("top200", 200), ("top50", 50)):
        D = rows_for(build(top_n=n, rank_min=1, symbols="all"), lo, hi)
        r = {"months": int(D.month.nunique()), "coins_per_month": round(float(D.groupby("month").size().mean()), 1)}
        for nm, col in (("age", "logage"), ("low_ivol", "negivol"), ("composite", "comp")):
            r[nm] = {"simple": book(D, col, "simple"), "log": book(D, col, "ret")}
            Ds = D.assign(ret=D.simple)
            b = fm(Ds, [col])[col]
            r[nm]["fm_simple"] = dict(mean_pct=round(float(b.mean() * 100), 2), t=round(float(nw_tstat(b.values, 3)), 2))
            q = D.groupby("month")[col].rank(pct=True)
            r[nm]["short_leg_mean_simple_pct"] = round(float(D[q <= 0.2].groupby("month").simple.mean().mean() * 100), 2)
            r[nm]["long_leg_mean_simple_pct"] = round(float(D[q > 0.8].groupby("month").simple.mean().mean() * 100), 2)
        res[uni] = r
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E069_{partition}_results.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
