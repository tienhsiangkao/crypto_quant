"""E067 — H050: 30-day mean funding rate as a monthly cross-sectional characteristic (spec: REGISTRY H050).

Reproduce: python -m research.experiments.E067_funding_level discovery|validation   (no holdout: funding family spent)
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E044_listing_drift import PERP_MAP, first_day
from research.experiments.E048_price_and_illiquidity import fm
from src.data.store import PROC
from src.data.xs_panel import build
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2020-03-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01")}
COST = 0.0015


def perp_data(p):
    f = PROC / f"um_{p}_funding.parquet"
    k = PROC / f"um_{p}_1h.parquet"
    if not (f.exists() and k.exists()):
        return None
    fd = pd.read_parquet(f)
    fr = fd.funding_rate * 8 / fd.funding_interval_hours.fillna(8)
    c = pd.read_parquet(k, columns=["close"]).close
    c.index = c.index + pd.Timedelta(hours=1)
    return fr, fd.funding_rate, c[c.index.hour == 0], c.index[0]


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    X = build(top_n=200, rank_min=1, symbols="all")
    R, U = X["R"], X["U"]
    mkt = R.where(U).mean(axis=1)
    AB = R.sub(mkt, axis=0)
    months = list(pd.date_range(lo, hi, freq="MS", tz="UTC"))
    pairs = [(d, n) for d, n in zip(months[:-1], months[1:]) if n <= AB.index[-1]]
    syms = {t for d, _ in pairs for t in U.columns[U.loc[d]]}
    PD = {t: perp_data(PERP_MAP[t]) for t in syms if PERP_MAP.get(t)}
    first = {t: first_day("spot", t, False) for t in syms}
    rows = []
    for d, nxt in pairs:
        seg = AB.loc[(AB.index > d) & (AB.index <= nxt)]
        past = R.loc[(R.index > d - pd.Timedelta(days=30)) & (R.index <= d)]
        m = mkt.loc[past.index]
        for t in U.columns[U.loc[d]]:
            pdx = PD.get(t)
            if pdx is None or first.get(t) is None or seg[t].notna().mean() < 0.8:
                continue
            fr8, fr_raw, pc, p0 = pdx
            if p0 > d - pd.Timedelta(days=30):
                continue
            f30 = fr8.loc[(fr8.index > d - pd.Timedelta(days=30)) & (fr8.index <= d)]
            y = past[t]
            ok = y.notna() & m.notna()
            if len(f30) < 60 or ok.sum() < 20:
                continue
            b = np.polyfit(m[ok], y[ok], 1)
            a, z = pc.loc[:d].dropna(), pc.loc[:nxt].dropna()
            pret = float(z.iloc[-1] / a.iloc[-1] - 1) if len(a) and len(z) and a.index[-1] >= d - pd.Timedelta(days=2) else np.nan
            fpaid = float(fr_raw.loc[(fr_raw.index > d) & (fr_raw.index <= nxt)].sum())
            rows.append(dict(month=d, ticker=t, ret=float(seg[t].sum()), fund=float(f30.mean()), pret=pret, fpaid=fpaid,
                             ivol=float((y[ok] - np.polyval(b, m[ok])).std()), logage=float(np.log(max((d - first[t]).days, 1)))))
    D = pd.DataFrame(rows)
    res = {"partition": partition, "months": int(D.month.nunique()), "coins_per_month": round(float(D.groupby("month").size().mean()), 1),
           "mean_fund_bp_per_8h": round(float(D.fund.mean() * 1e4), 2),
           "corr_fund_ivol": round(float(D.groupby("month").apply(lambda g: g.fund.corr(g.ivol, method="spearman")).mean()), 3),
           "corr_fund_age": round(float(D.groupby("month").apply(lambda g: g.fund.corr(g.logage, method="spearman")).mean()), 3)}
    for nm, cols in (("primary_fund", ["fund"]), ("joint_fund_ivol_age", ["fund", "ivol", "logage"])):
        b = fm(D, cols)
        res[nm] = {c: dict(mean_pct=round(float(b[c].mean() * 100), 2), t=round(float(nw_tstat(b[c].values, 3)), 2)) for c in cols}
        if nm == "primary_fund":
            res["by_year_pct"] = {int(y): round(float(g.mean() * 100), 2) for y, g in b["fund"].groupby(b.index.year)}
    px, fd, net, prev = [], [], [], None
    for _, g in D.dropna(subset=["pret"]).groupby("month"):
        if len(g) < 20:
            continue
        q = g.fund.rank(pct=True)
        L, S = g[q <= 0.2], g[q > 0.8]
        p_sp = L.pret.mean() - S.pret.mean()
        f_sp = S.fpaid.mean() - L.fpaid.mean()          # short receives, long pays
        w = {**{k: 1 / len(L) for k in L.ticker}, **{k: -1 / len(S) for k in S.ticker}}
        turn = sum(abs(w.get(k, 0) - (prev or {}).get(k, 0)) for k in set(w) | set(prev or {}))
        px.append(p_sp)
        fd.append(f_sp)
        net.append(p_sp + f_sp - COST * turn)
        prev = w
    px, fd, net = map(np.array, (px, fd, net))
    res["carry_book_low_minus_high"] = dict(months=len(net), price_pct=round(float(px.mean() * 100), 2), price_t=round(float(nw_tstat(px, 3)), 2),
                                            funding_pct=round(float(fd.mean() * 100), 2), net_pct=round(float(net.mean() * 100), 2),
                                            net_t=round(float(nw_tstat(net, 3)), 2), net_sharpe=round(float(net.mean() / net.std(ddof=1) * np.sqrt(12)), 2),
                                            worst_pct=round(float(net.min() * 100), 1))
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E067_{partition}_results.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
