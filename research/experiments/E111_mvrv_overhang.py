"""E111 — H098: capital-gains overhang (on-chain MVRV) predicts next-month coin returns (spec: REGISTRY H098).

Data: data/{processed,holdout}/coinmetrics_mvrv_daily.parquet (scripts/fetch_coinmetrics.py) + Binance spot panel (xs_panel).
Reproduce: python -m research.experiments.E111_mvrv_overhang discovery|validation|holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E044_listing_drift import first_day
from research.experiments.E101_defi_fundamentals import book, fm
from src.data.store import HOLD, LOG, PROC
from src.data.xs_panel import build

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2019-01-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01"), "holdout": ("2025-01-01", "2026-11-01")}
MINN = 15
EXCL = {"usdt", "usdc", "busd", "dai", "gusd", "pax", "husd", "usdk", "sai", "paxg", "xaut", "wbtc", "weth", "hbtc", "renbtc", "wnxm"}


def mvrv(ho):
    M = pd.read_parquet(PROC / "coinmetrics_mvrv_daily.parquet")
    if ho:
        M = pd.concat([M, pd.read_parquet(HOLD / "coinmetrics_mvrv_daily.parquet")])
    M = M[~M.asset.str.contains("_") & ~M.asset.isin(EXCL)]
    M = M.assign(sym=M.asset.str.upper() + "USDT").drop_duplicates(["sym", "date"])
    return M.pivot(index="date", columns="sym", values="CapMVRVCur").where(lambda x: x > 0)


def rows(partition):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_1h_all_universe + coinmetrics_mvrv_daily\tH098 final holdout test (registry)\n")
    X = build(top_n=200, rank_min=1, symbols="all", include_holdout=ho, hold_only_symbols=ho)
    R, U = X["R"], X["U"]
    MV = np.log(mvrv(ho))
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
        r12 = R.loc[(R.index > d - pd.Timedelta(days=365)) & (R.index <= d - pd.Timedelta(days=30))]
        m30 = mkt.loc[r30.index]
        a = d - pd.Timedelta(days=2)
        for t in U.columns[U.loc[d]]:
            if t not in MV.columns or seg[t].notna().mean() < 0.8 or not np.isfinite(MV[t].get(a, np.nan)):
                continue
            row = dict(month=d, ticker=t, ret=float(seg[t].sum()), simple=float(np.expm1(segr[t].sum())), mom1=float(r30[t].sum()),
                       cgo=float(MV[t][a]), mom12=float(r12[t].sum()) if r12[t].notna().sum() >= 250 else np.nan)
            y, ok = r30[t], r30[t].notna() & m30.notna()
            if ok.sum() >= 20:
                bb = np.polyfit(m30[ok], y[ok], 1)
                row["ivol"] = float((y[ok] - np.polyval(bb, m30[ok])).std())
            if t not in first:
                first[t] = first_day("spot", t, ho)
            row["logage"] = float(np.log(max((d - first[t]).days, 1))) if first[t] is not None else np.nan
            out.append(row)
    return pd.DataFrame(out)


def run(partition="discovery"):
    D = rows(partition)
    D.to_csv(ROOT / f"research/experiments/E111_{partition}_rows.csv", index=False)
    n = D.groupby("month").size()
    res = {"partition": partition, "months_ge15": int((n >= MINN).sum()), "coins_per_month_median": float(n.median()),
           "coins_per_month_max": int(n.max())}
    if (n >= MINN).sum() < 6:
        res["verdict"] = "insufficient coverage (< 6 months with >= 15 coins)"
    else:
        W = D[D.month.isin(n[n >= MINN].index)]
        b, s = fm(W, ["cgo"])
        J = W.dropna(subset=["mom12", "ivol", "logage"])
        res.update(primary=s["cgo"], pass_=bool(s["cgo"]["mean_pct"] > 0 and s["cgo"]["t"] >= (2.0 if partition == "discovery" else 1.65)),
                   by_year_pct={int(y): round(float(x.mean() * 100), 2) for y, x in b.cgo.groupby(pd.DatetimeIndex(b.index).year)},
                   joint_mom1_mom12_ivol_age=fm(J, ["cgo", "mom1", "mom12", "ivol", "logage"])[1], joint_n_median=float(J.groupby("month").size().median()),
                   book_tercile_simple=book(W, "cgo"),
                   corr_with_mom12=round(float(J.groupby("month").apply(lambda g: g.cgo.corr(g.mom12, method="spearman"), include_groups=False).mean()), 3))
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E111_{partition}_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
