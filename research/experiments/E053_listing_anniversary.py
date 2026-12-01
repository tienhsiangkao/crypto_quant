"""E053 — H040: listing-anniversary dip, CAR(d0+350, d0+380) (spec: REGISTRY H040).

Reproduce: python -m research.experiments.E053_listing_anniversary discovery|validation|holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E023_perp_listing_event import clustered_t
from research.experiments.E044_listing_drift import PERP_MAP, UNIV, first_day, funding_sum
from src.data.store import LOG
from src.data.xs_panel import build

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2019-01-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01"),
       "holdout": ("2025-01-01", "2026-11-01")}               # partition of the anniversary date d0+365
COST = 0.0015
WINDOWS = {"primary": (350, 380), "m6": (170, 200), "placebo_early": (290, 320), "placebo_late": (410, 440)}


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_1h_all_universe, um funding\tH040 final holdout test (registry)\n")
    X = build(top_n=200, rank_min=1, symbols="all", include_holdout=ho, hold_only_symbols=ho)
    R, U, P = X["R"], X["U"], X["P"]
    AB = R.sub(R.where(U).mean(axis=1), axis=0)
    ms = np.expm1(R).where(U).mean(axis=1)
    rows = []
    for s in sorted(UNIV):
        d0 = first_day("spot", s, ho)
        if d0 is None or d0 < pd.Timestamp("2019-01-01", tz="UTC") or s not in AB.columns:
            continue
        ann = d0 + pd.Timedelta(days=365)
        if not (lo <= ann < hi):
            continue
        rec = dict(ticker=s, month=ann.strftime("%Y-%m"))
        for nm, (a_, b_) in WINDOWS.items():
            a, b = d0 + pd.Timedelta(days=a_), d0 + pd.Timedelta(days=b_)
            if b > AB.index[-1] or a < AB.index[0]:
                rec[nm] = np.nan
                continue
            seg = AB.loc[(AB.index > a) & (AB.index <= b), s]
            rs = R.loc[(R.index > a) & (R.index <= b), s]
            ok = seg.notna().mean() >= 0.8 and not (rs.abs() > 1.5).any()
            rec[nm] = float(seg.sum()) if ok else np.nan
        a, b = d0 + pd.Timedelta(days=350), d0 + pd.Timedelta(days=380)
        p = PERP_MAP.get(s)
        pf = first_day("um", p, ho) if p else None
        rec["perp"] = bool(pf is not None and pf <= a)
        if rec["perp"] and np.isfinite(rec["primary"]):
            pa, pb = P[s].loc[:a].dropna(), P[s].loc[:b].dropna()
            rc = float(pb.iloc[-1] / pa.iloc[-1] - 1)
            rm = float(np.prod(1 + ms.loc[(ms.index > a) & (ms.index <= b)].fillna(0)) - 1)
            rec["short_net"] = rm - rc - 2 * COST + funding_sum(p, a, b, ho)
        rows.append(rec)
    D = pd.DataFrame(rows)
    D.to_csv(ROOT / f"research/experiments/E053_{partition}_events.csv", index=False)

    def blk(g, col):
        g = g[g[col].notna()]
        if len(g) < 5:
            return dict(n=len(g))
        m, t = clustered_t(g[col] * 100, g.month)
        return dict(n=len(g), mean_pct=round(float(m), 2), t=round(float(t), 2), median_pct=round(float(g[col].median() * 100), 2))

    res = {"partition": partition, **{nm: blk(D, nm) for nm in WINDOWS}, "with_perp": blk(D[D.perp], "primary")}
    if "short_net" in D and D.short_net.notna().sum() >= 5:
        res["short_economics"] = blk(D, "short_net")
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E053_{partition}_results.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
