"""E066 — H049: realized skewness of hourly returns (lottery) predicts low next-month returns (spec: REGISTRY H049).

Reproduce: python -m research.experiments.E066_realized_skew discovery|validation|holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import kurtosis, skew

import src  # noqa: F401
from research.experiments.E044_listing_drift import first_day
from research.experiments.E048_price_and_illiquidity import fm
from src.data.store import HOLD, LOG, PROC
from src.data.xs_panel import build
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2019-07-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01"),
       "holdout": ("2025-01-01", "2026-10-01")}
COST = 0.0015


def hourly_moments(sym, months, ho):
    parts = [pd.read_parquet(r / f"spot_{sym}_1h.parquet", columns=["close"]).close
             for r in ((PROC, HOLD) if ho else (PROC,)) if (r / f"spot_{sym}_1h.parquet").exists()]
    c = pd.concat(parts)
    c = c[~c.index.duplicated()].sort_index()
    c.index = c.index + pd.Timedelta(hours=1)
    c = c.asfreq("1h")
    r = np.log(c).diff()
    out = {}
    for d in months:
        x = r.loc[(r.index > d - pd.Timedelta(days=30)) & (r.index <= d)].dropna().values
        if len(x) >= 500 and x.std() > 0:
            out[d] = (float(skew(x)), float(kurtosis(x)))
    return out


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_1h_all_universe\tH049 final holdout test (registry)\n")
    X = build(top_n=200, rank_min=1, symbols="all", include_holdout=ho, hold_only_symbols=ho)
    R, U = X["R"], X["U"]
    mkt = R.where(U).mean(axis=1)
    AB = R.sub(mkt, axis=0)
    months = [m for m in pd.date_range(lo, hi, freq="MS", tz="UTC")]
    pairs = [(d, n) for d, n in zip(months[:-1], months[1:]) if n <= AB.index[-1]]
    need = {}
    for d, _ in pairs:
        for t in U.columns[U.loc[d]]:
            need.setdefault(t, []).append(d)
    mom = {t: hourly_moments(t, ds, ho) for t, ds in need.items()}
    first = {t: first_day("spot", t, ho) for t in need}
    rows = []
    for d, nxt in pairs:
        seg = AB.loc[(AB.index > d) & (AB.index <= nxt)]
        past = R.loc[(R.index > d - pd.Timedelta(days=30)) & (R.index <= d)]
        m = mkt.loc[past.index]
        for t in U.columns[U.loc[d]]:
            y = past[t]
            ok = y.notna() & m.notna()
            if d not in mom[t] or ok.sum() < 20 or first.get(t) is None or seg[t].notna().mean() < 0.8:
                continue
            b = np.polyfit(m[ok], y[ok], 1)
            sk, ku = mom[t][d]
            rows.append(dict(month=d, ticker=t, ret=float(seg[t].sum()), rskew=sk, rkurt=ku,
                             ivol=float((y[ok] - np.polyval(b, m[ok])).std()),
                             logage=float(np.log(max((d - first[t]).days, 1)))))
    D = pd.DataFrame(rows)
    res = {"partition": partition, "months": int(D.month.nunique()), "coins_per_month": round(float(D.groupby("month").size().mean()), 1),
           "corr_skew_ivol": round(float(D.groupby("month").apply(lambda g: g.rskew.corr(g.ivol, method="spearman")).mean()), 3),
           "corr_skew_age": round(float(D.groupby("month").apply(lambda g: g.rskew.corr(g.logage, method="spearman")).mean()), 3)}
    for nm, cols in (("primary_rskew", ["rskew"]), ("joint_skew_ivol", ["rskew", "ivol"]), ("joint_skew_ivol_age", ["rskew", "ivol", "logage"]),
                     ("rkurt", ["rkurt"])):
        b = fm(D, cols)
        res[nm] = {c: dict(mean_pct=round(float(b[c].mean() * 100), 2), t=round(float(nw_tstat(b[c].values, 3)), 2)) for c in cols}
        if nm == "primary_rskew":
            res["by_year_pct"] = {int(y): round(float(g.mean() * 100), 2) for y, g in b["rskew"].groupby(b.index.year)}
    qs, net, prev = [], [], None
    for _, g in D.groupby("month"):
        if len(g) < 20:
            continue
        q = g.rskew.rank(pct=True)
        lo_, hi_ = g[q <= 0.2], g[q > 0.8]
        sp = lo_.ret.mean() - hi_.ret.mean()
        w = {**{k: 1 / len(lo_) for k in lo_.ticker}, **{k: -1 / len(hi_) for k in hi_.ticker}}
        turn = sum(abs(w.get(k, 0) - (prev or {}).get(k, 0)) for k in set(w) | set(prev or {}))
        qs.append(sp)
        net.append(sp - COST * turn)
        prev = w
    qs, net = np.array(qs), np.array(net)
    res["quintile_lowskew_minus_highskew"] = dict(mean_pct=round(float(qs.mean() * 100), 2), t=round(float(nw_tstat(qs, 3)), 2),
                                                  net_mean_pct=round(float(net.mean() * 100), 2),
                                                  net_sharpe=round(float(net.mean() / net.std(ddof=1) * np.sqrt(12)), 2))
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E066_{partition}_results.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
