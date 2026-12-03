"""E116 — H103: Wikipedia attention spikes precede underperformance (spec: REGISTRY H103).

Data: data/{processed,holdout}/wiki_pageviews_daily.parquet (scripts/fetch_wiki_pageviews.py) + Binance spot panel (xs_panel).
Reproduce: python -m research.experiments.E116_wiki_attention discovery|validation|holdout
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
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2019-01-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01"), "holdout": ("2025-01-01", "2026-11-01")}
MINN = 15


def views(ho):
    V = pd.read_parquet(PROC / "wiki_pageviews_daily.parquet")
    if ho:
        V = pd.concat([V, pd.read_parquet(HOLD / "wiki_pageviews_daily.parquet")])
    V = V.assign(sym=V.base + "USDT").drop_duplicates(["sym", "date"])
    W = V.pivot(index="date", columns="sym", values="views")
    return W.reindex(pd.date_range(W.index.min(), W.index.max(), freq="1D", tz="UTC"))


def asvi(W, d):
    """ln(mean views over the 7 days before d) - ln(median of the 26 prior weekly means); NaN if coverage rules fail."""
    w7 = W.loc[(W.index >= d - pd.Timedelta(days=7)) & (W.index < d)].mean()
    weeks = []
    for k in range(1, 27):
        e = d - pd.Timedelta(days=7 * k)
        weeks.append(W.loc[(W.index >= e - pd.Timedelta(days=7)) & (W.index < e)].mean())
    Wk = pd.DataFrame(weeks)
    ok = ((Wk > 0).sum() >= 20) & (w7 >= 10)
    return (np.log(w7) - np.log(Wk.where(Wk > 0).median())).where(ok)


def rows(partition, horizon="month"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    X = build(top_n=200, rank_min=1, symbols="all", include_holdout=ho, hold_only_symbols=ho)
    R, U, QV = X["R"], X["U"], X["qv30"]
    W = views(ho)
    mkt = R.where(U).mean(axis=1)
    AB = R.sub(mkt, axis=0)
    starts = list(pd.date_range(lo, hi, freq="MS" if horizon == "month" else "W-MON", tz="UTC"))
    out, first = [], {}
    for d, nxt in zip(starts[:-1], starts[1:]):
        if nxt > AB.index[-1]:
            continue
        a = asvi(W, d)
        seg = AB.loc[(AB.index > d) & (AB.index <= nxt)]
        segr = R.loc[(R.index > d) & (R.index <= nxt)]
        r30 = R.loc[(R.index > d - pd.Timedelta(days=30)) & (R.index <= d)]
        m30 = mkt.loc[r30.index]
        for t in U.columns[U.loc[d]]:
            if t not in a.index or not np.isfinite(a[t]) or seg[t].notna().mean() < 0.8:
                continue
            row = dict(month=d, ticker=t, ret=float(seg[t].sum()), simple=float(np.expm1(segr[t].sum())), asvi=float(a[t]),
                       mom1=float(r30[t].sum()))
            q0, q1 = QV[t].get(d, np.nan), QV[t].loc[(QV.index > d - pd.Timedelta(days=210)) & (QV.index <= d - pd.Timedelta(days=30))].mean()
            row["abvol"] = float(np.log(q0 / q1)) if q0 > 0 and q1 > 0 else np.nan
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
    if partition == "holdout":
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_1h_all_universe + wiki_pageviews_daily\tH103 final holdout test (registry)\n")
    D = rows(partition)
    D.to_csv(ROOT / f"research/experiments/E116_{partition}_rows.csv", index=False)
    n = D.groupby("month").size()
    res = {"partition": partition, "months_ge15": int((n >= MINN).sum()), "coins_per_month_median": float(n.median()) if len(n) else 0}
    if (n >= MINN).sum() < 6:
        res["verdict"] = "insufficient coverage (< 6 months with >= 15 coins)"
    else:
        Wd = D[D.month.isin(n[n >= MINN].index)]
        b, s = fm(Wd, ["asvi"])
        J = Wd.dropna(subset=["abvol", "ivol", "logage"])
        res.update(primary=s["asvi"], pass_=bool(s["asvi"]["mean_pct"] < 0 and s["asvi"]["t"] <= (-2.0 if partition == "discovery" else -1.65)),
                   by_year_pct={int(y): round(float(x.mean() * 100), 2) for y, x in b.asvi.groupby(pd.DatetimeIndex(b.index).year)},
                   joint_mom1_abvol_ivol_age=fm(J, ["asvi", "mom1", "abvol", "ivol", "logage"])[1], book_tercile_simple=book(Wd, "asvi"),
                   corr_with_abvol=round(float(J.groupby("month").apply(lambda g: g.asvi.corr(g.abvol, method="spearman"), include_groups=False).mean()), 3))
        Wk = rows(partition, "week")
        nk = Wk.groupby("month").size()
        Wk = Wk[Wk.month.isin(nk[nk >= MINN].index)]
        bw = []
        for m, g in Wk.groupby("month"):
            x = (g.asvi.rank(pct=True) - 0.5)
            x = x - x.mean()
            bw.append(float(np.linalg.lstsq(x.values[:, None], g.ret.values - g.ret.mean(), rcond=None)[0][0]))
        res["weekly"] = dict(weeks=len(bw), mean_pct=round(float(np.mean(bw) * 100), 3), t=round(float(nw_tstat(np.array(bw), 4)), 2))
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E116_{partition}_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
