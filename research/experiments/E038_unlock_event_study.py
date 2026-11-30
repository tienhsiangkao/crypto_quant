"""E038 — H023: price behaviour around large insider/investor cliff unlocks (spec: REGISTRY H023).

Reproduce: python -m research.experiments.E038_unlock_event_study discovery
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from research.experiments.E023_perp_listing_event import clustered_t
from research.experiments.E021_tail_fade_strategy import MAP
from src.data.store import LOG, PROC
from src.data.xs_panel import build

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2017-01-01", "2022-12-01"), "validation": ("2023-01-01", "2024-12-01"),
       "holdout": ("2025-01-01", "2026-10-01")}


def perp_first():
    out = {}
    for c, p in MAP.items():
        f = PROC / f"um_{p}_1h.parquet"
        if f.exists():
            out[c] = pd.read_parquet(f, columns=["close"]).index[0].floor("1D")
    return out


def select(E, kind, lo, hi, first_spot):
    if kind == "SELLER":
        x = E[E.seller_pct >= 0.02]
    else:
        x = E[(E.other_pct >= 0.02) & (E.seller_pct.fillna(0) < 0.005)]
    x = x[(x.day >= lo) & (x.day < hi) & x.ticker.isin(first_spot)]
    x = x[[(d - first_spot[t]).days >= 60 for t, d in zip(x.ticker, x.day)]]
    keep, last = [], {}
    for i, r in x.sort_values("day").iterrows():   # first event per coin within 30 days
        if r.ticker in last and (r.day - last[r.ticker]).days < 30:
            continue
        keep.append(i)
        last[r.ticker] = r.day
    return x.loc[keep]


def run(partition="discovery"):
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_1h_all_universe\tH023 final holdout test (registry)\n")
    E = pd.read_parquet(ROOT / "data/processed/unlock_events.parquet")
    X = build(top_n=200, rank_min=1, symbols="all", include_holdout=ho)
    R, U = X["R"], X["U"]
    mkt = R.where(U).mean(axis=1)
    AB = R.sub(mkt, axis=0)
    first_spot = {c: R[c].first_valid_index() for c in R.columns if R[c].first_valid_index() is not None}
    pf = perp_first()
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    res = {"partition": partition}
    allrows = []
    for kind in ("SELLER", "OTHER"):
        ev = select(E, kind, lo, hi, first_spot)
        rows = []
        for _, r in ev.iterrows():
            if r.ticker not in AB.columns or r.day not in AB.index:
                continue
            i0 = AB.index.get_loc(r.day)
            a = AB[r.ticker]

            def car(s, e):
                seg = a.iloc[i0 + s: i0 + e + 1]
                return float(seg.sum()) if seg.notna().sum() >= 0.8 * (e - s + 1) else np.nan

            if i0 + 31 >= len(AB):
                continue
            size = r.seller_pct if kind == "SELLER" else r.other_pct
            rows.append(dict(kind=kind, ticker=r.ticker, d0=r.day, month=r.day.strftime("%Y-%m"), size=size,
                             shortable=bool(r.ticker in pf and (r.day - pf[r.ticker]).days >= 30),
                             car_m30_p5=car(-30, 5), car_m30_m1=car(-30, -1), car_0_p30=car(0, 30), car_m5_p5=car(-5, 5)))
        D = pd.DataFrame(rows)
        allrows.append(D)

        def blk(g):
            out = {"n": int(g.car_m30_p5.notna().sum())}
            for c in ("car_m30_p5", "car_m30_m1", "car_m5_p5", "car_0_p30"):
                m, t = clustered_t(g[c] * 1e4, g.month) if len(g) >= 5 else (np.nan, np.nan)
                out[c] = dict(mean_bp=round(m, 1) if np.isfinite(m) else None, t=round(t, 2) if np.isfinite(t) else None,
                              median_bp=round(float(g[c].median() * 1e4), 1) if len(g) else None)
            return out
        res[kind] = blk(D)
        if kind == "SELLER" and len(D):
            D["bucket"] = pd.cut(D["size"], [0.02, 0.05, 0.20, np.inf], labels=["2-5%", "5-20%", ">20%"])
            res["SELLER_by_size"] = {str(k): blk(g) for k, g in D.groupby("bucket", observed=True)}
            res["SELLER_by_shortable"] = {("shortable" if k else "not_shortable"): blk(g) for k, g in D.groupby("shortable")}
            res["SELLER_by_year_car_m30_p5_bp"] = {int(y): round(float(g.car_m30_p5.mean() * 1e4), 1) for y, g in D.groupby(D.d0.dt.year)}
    pd.concat(allrows).to_csv(ROOT / f"research/experiments/E038_{partition}_events.csv", index=False)
    print(json.dumps(res, indent=1, default=float))
    (ROOT / f"research/experiments/E038_{partition}_results.json").write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
