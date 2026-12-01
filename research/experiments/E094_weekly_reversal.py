"""E094 — H076 weekly reversal among liquid coins; H077 volume x return interaction (spec: REGISTRY H076, H077).

Reproduce: python -m research.experiments.E094_weekly_reversal discovery|validation|holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from src.data.store import LOG
from src.data.xs_panel import build
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2019-01-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01"), "holdout": ("2025-01-01", "2026-11-01")}
COST = 0.0015


def dr(x):
    r = x.rank(pct=True) - 0.5
    return r - r.mean()


def rows(partition):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_1h_all_universe\tH076/H077 final holdout test (registry)\n")
    X = build(top_n=100, rank_min=1, symbols="all", include_holdout=ho, hold_only_symbols=ho)
    R, U = X["R"], X["U"]
    mkt = R.where(U).mean(axis=1)
    AB = R.sub(mkt, axis=0)
    out = []
    for d in pd.date_range(lo, hi, freq="W-MON", tz="UTC"):
        if d + pd.Timedelta(days=8) > min(hi, AB.index[-1]) or d not in U.index:
            continue
        past = AB.loc[(AB.index > d - pd.Timedelta(days=7)) & (AB.index <= d)]
        fut = AB.loc[(AB.index > d) & (AB.index <= d + pd.Timedelta(days=7))]
        fut1 = AB.loc[(AB.index > d + pd.Timedelta(days=1)) & (AB.index <= d + pd.Timedelta(days=8))]
        futs = R.loc[(R.index > d) & (R.index <= d + pd.Timedelta(days=7))]
        rk = X["qv30"].loc[d].where(U.loc[d]).rank(ascending=False)
        for t in U.columns[U.loc[d]]:
            if past[t].notna().sum() < 6 or fut[t].notna().sum() < 6:
                continue
            out.append(dict(week=d, ticker=t, r=float(past[t].sum()), y=float(fut[t].sum()), y1=float(fut1[t].sum()),
                            simple=float(np.expm1(futs[t].sum())), top50=bool(rk[t] <= 50)))
    return pd.DataFrame(out), lo, hi, ho


def weekly_volume(ho):
    """Daily quote volume per symbol (sum of hourly), indexed by the end of the UTC day."""
    from src.data.store import HOLD, PROC
    from src.data.xs_panel import STABLE
    vols = {}
    files = sorted(PROC.glob("spot_*_1h.parquet"))
    if ho:
        have = {f.name for f in files}
        files += sorted(f for f in HOLD.glob("spot_*_1h.parquet") if f.name not in have)
    for p in files:
        s = p.name.split("_")[1]
        if s in STABLE:
            continue
        q = pd.read_parquet(p, columns=["quote_volume"]).quote_volume
        if ho and p.parent == PROC and (HOLD / p.name).exists():
            q = pd.concat([q, pd.read_parquet(HOLD / p.name, columns=["quote_volume"]).quote_volume])
        v = q.resample("1D").sum(min_count=1)
        v.index = v.index + pd.Timedelta(days=1)
        vols[s] = v
    return pd.DataFrame(vols).sort_index()


def fm(D, cols, y="y", lags=4):
    out = []
    for w, g in D.groupby("week"):
        if len(g) < 20:
            continue
        Xm = np.column_stack([g[c].values for c in cols])
        b = np.linalg.lstsq(Xm, g[y].values - g[y].mean(), rcond=None)[0]
        out.append((w, *b))
    b = pd.DataFrame(out, columns=["week", *cols]).set_index("week")
    return b, {c: dict(mean_bp=round(float(b[c].mean() * 1e4), 1), t=round(float(nw_tstat(b[c].values, lags)), 2)) for c in cols}


def book(D, mask=None):
    net, prev = [], None
    for _, g in D.groupby("week"):
        if len(g) < 20:
            continue
        q = g.r.rank(pct=True)
        L, S = g[q <= 0.2], g[q > 0.8]
        if mask is not None:
            L, S = L[mask.loc[L.index]], S[mask.loc[S.index]]
            if len(L) < 3 or len(S) < 3:
                continue
        w = {**{k: 1 / len(L) for k in L.ticker}, **{k: -1 / len(S) for k in S.ticker}}
        turn = sum(abs(w.get(k, 0) - (prev or {}).get(k, 0)) for k in set(w) | set(prev or {}))
        net.append(L.simple.mean() - S.simple.mean() - COST * turn)
        prev = w
    net = np.array(net)
    return dict(weeks=len(net), net_pct=round(float(net.mean() * 100), 2), t=round(float(nw_tstat(net, 4)), 2),
                sharpe=round(float(net.mean() / net.std(ddof=1) * np.sqrt(52)), 2),
                median_pct=round(float(np.median(net) * 100), 2), worst_pct=round(float(net.min() * 100), 1))


def run(partition="discovery"):
    D, lo, hi, ho = rows(partition)
    V = weekly_volume(ho)
    v = []
    for r in D.itertuples():
        s = V[r.ticker] if r.ticker in V else None
        if s is None:
            v.append(np.nan)
            continue
        a = s.loc[(s.index > r.week - pd.Timedelta(days=7)) & (s.index <= r.week)].sum()
        b = s.loc[(s.index > r.week - pd.Timedelta(days=63)) & (s.index <= r.week - pd.Timedelta(days=7))]
        v.append(np.log(a / (b.sum() / len(b) * 7)) if len(b) >= 49 and a > 0 and b.sum() > 0 else np.nan)
    D["v"] = v
    D["rr"] = D.groupby("week").r.transform(dr)
    res = {"partition": partition, "weeks": int(D.week.nunique()), "coins_per_week": round(float(D.groupby("week").size().mean()), 1)}
    b, s = fm(D, ["rr"])
    res["H076_primary"] = s["rr"]
    res["H076_by_year_bp"] = {int(y): round(float(x.mean() * 1e4), 1) for y, x in b.rr.groupby(b.index.year)}
    res["H076_skip1"] = fm(D, ["rr"], y="y1")[1]["rr"]
    T = D[D.top50].copy()
    T["rr"] = T.groupby("week").r.transform(dr)
    res["H076_top50"] = fm(T, ["rr"])[1]["rr"]
    res["H076_book_simple"] = book(D)
    W = D.dropna(subset=["v"]).copy()
    W["rr"] = W.groupby("week").r.transform(dr)
    W["vv"] = W.groupby("week").v.transform(dr)
    W["rv"] = W.rr * W.vv
    W["rv"] = W.rv - W.groupby("week").rv.transform("mean")
    b2, s2 = fm(W, ["rr", "vv", "rv"])
    res["H077_primary_interaction"] = s2["rv"]
    res["H077_joint"] = s2
    res["H077_by_year_bp"] = {int(y): round(float(x.mean() * 1e4), 1) for y, x in b2.rv.groupby(b2.index.year)}
    med = W.groupby("week").v.transform("median")
    res["H077_book_low_volume_moves"] = book(W, W.v < med)
    res["H077_book_high_volume_moves"] = book(W, W.v >= med)
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E094_{partition}_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
