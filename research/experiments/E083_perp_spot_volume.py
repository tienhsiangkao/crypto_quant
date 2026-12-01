"""E083 — H065: perp/spot volume ratio (leverage share of trading) predicts next-month returns (spec: REGISTRY H065).

Reproduce: python -m research.experiments.E083_perp_spot_volume discovery|validation|holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E044_listing_drift import PERP_MAP, first_day
from research.experiments.E048_price_and_illiquidity import fm
from src.data.store import HOLD, LOG, PROC
from src.data.xs_panel import build
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2020-07-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01"), "holdout": ("2025-01-01", "2026-11-01")}
COST = 0.0015


def perp_info(p, ho):
    k = PROC / f"um_{p}_1h.parquet"
    if not k.exists() and not (ho and (HOLD / f"um_{p}_1h.parquet").exists()):
        return None
    parts = [pd.read_parquet(k, columns=["quote_volume"])] if k.exists() else []
    if ho and (HOLD / f"um_{p}_1h.parquet").exists():
        parts.append(pd.read_parquet(HOLD / f"um_{p}_1h.parquet", columns=["quote_volume"]))
    q = pd.concat(parts).quote_volume
    q = q[~q.index.duplicated()]
    v = q.resample("1D").sum(min_count=1)
    v.index = v.index + pd.Timedelta(days=1)          # day-d value = volume of the day ending at d 00:00
    f = None
    for root in (PROC, HOLD) if ho else (PROC,):
        fp = root / f"um_{p}_funding.parquet"
        if fp.exists():
            fd = pd.read_parquet(fp)
            s = fd.funding_rate * 8 / fd.funding_interval_hours.fillna(8)
            f = s if f is None else pd.concat([f, s])
    return v, (f[~f.index.duplicated()].sort_index() if f is not None else None), q.index[0]


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_1h panel + um_*_1h quote volume + funding\tH065 final holdout test (registry)\n")
    X = build(top_n=200, rank_min=1, symbols="all", include_holdout=ho, hold_only_symbols=ho)
    R, U, QV = X["R"], X["U"], X["qv30"]
    mkt = R.where(U).mean(axis=1)
    AB = R.sub(mkt, axis=0)
    months = list(pd.date_range(lo, hi, freq="MS", tz="UTC"))
    pairs = [(d, n) for d, n in zip(months[:-1], months[1:]) if n <= AB.index[-1]]
    syms = {t for d, _ in pairs if d in U.index for t in U.columns[U.loc[d]]}
    PI = {t: perp_info(PERP_MAP[t], ho) for t in syms if PERP_MAP.get(t)}
    first = {t: first_day("spot", t, ho) for t in syms}
    rows = []
    for d, nxt in pairs:
        seg = AB.loc[(AB.index > d) & (AB.index <= nxt)]
        past = R.loc[(R.index > d - pd.Timedelta(days=30)) & (R.index <= d)]
        m = mkt.loc[past.index]
        for t in U.columns[U.loc[d]]:
            pi = PI.get(t)
            if pi is None or first.get(t) is None or seg[t].notna().mean() < 0.8:
                continue
            pv, fr, p0 = pi
            if p0 > d - pd.Timedelta(days=30):
                continue
            pv30 = pv.loc[(pv.index > d - pd.Timedelta(days=30)) & (pv.index <= d)]
            sv = QV.at[d, t] * 30
            if pv30.notna().sum() < 25 or not np.isfinite(sv) or sv <= 0 or pv30.sum() <= 0:
                continue
            y = past[t]
            ok = y.notna() & m.notna()
            if ok.sum() < 20:
                continue
            b = np.polyfit(m[ok], y[ok], 1)
            f30 = fr.loc[(fr.index > d - pd.Timedelta(days=30)) & (fr.index <= d)].mean() if fr is not None else np.nan
            rows.append(dict(month=d, ticker=t, ret=float(seg[t].sum()), simple=float(np.expm1(R[t].loc[(R.index > d) & (R.index <= nxt)].sum())),
                             lr=float(np.log(pv30.sum() * 30 / pv30.notna().sum() / sv)), fund=float(f30),
                             ivol=float((y[ok] - np.polyval(b, m[ok])).std()), logage=float(np.log(max((d - first[t]).days, 1)))))
    D = pd.DataFrame(rows)
    D["neglr"] = -D.lr
    res = {"partition": partition, "months": int(D.month.nunique()), "coins_per_month": round(float(D.groupby("month").size().mean()), 1),
           "median_perp_to_spot": round(float(np.exp(D.lr.median())), 2),
           "corr_lr_fund": round(float(D.groupby("month").apply(lambda g: g.lr.corr(g.fund, method="spearman")).mean()), 3),
           "corr_lr_ivol": round(float(D.groupby("month").apply(lambda g: g.lr.corr(g.ivol, method="spearman")).mean()), 3),
           "corr_lr_age": round(float(D.groupby("month").apply(lambda g: g.lr.corr(g.logage, method="spearman")).mean()), 3)}
    b = fm(D, ["lr"])
    res["primary"] = dict(mean_pct=round(float(b.lr.mean() * 100), 2), t=round(float(nw_tstat(b.lr.values, 3)), 2))
    res["by_year_pct"] = {int(y): round(float(g.mean() * 100), 2) for y, g in b.lr.groupby(b.index.year)}
    bj = fm(D, ["lr", "ivol", "logage"])
    res["joint_lr_ivol_age"] = {c: dict(mean_pct=round(float(bj[c].mean() * 100), 2), t=round(float(nw_tstat(bj[c].values, 3)), 2)) for c in bj.columns}
    sp, net, prev = [], [], None
    for _, g in D.groupby("month"):
        if len(g) < 20:
            continue
        q = g.neglr.rank(pct=True)
        L, S = g[q > 0.8], g[q <= 0.2]
        s = L.simple.mean() - S.simple.mean()
        w = {**{k: 1 / len(L) for k in L.ticker}, **{k: -1 / len(S) for k in S.ticker}}
        turn = sum(abs(w.get(k, 0) - (prev or {}).get(k, 0)) for k in set(w) | set(prev or {}))
        sp.append(s)
        net.append(s - COST * turn)
        prev = w
    net = np.array(net)
    res["book_low_minus_high_simple"] = dict(months=len(net), net_pct=round(float(net.mean() * 100), 2), t=round(float(nw_tstat(net, 3)), 2),
                                             sharpe=round(float(net.mean() / net.std(ddof=1) * np.sqrt(12)), 2),
                                             median_pct=round(float(np.median(net) * 100), 2), worst_pct=round(float(net.min() * 100), 1))
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E083_{partition}_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
