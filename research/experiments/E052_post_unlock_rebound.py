"""E052 — H039: post-unlock rebound, CAR(d0+6, d0+35) on H024 events (spec: REGISTRY H039).

Reproduce: python -m research.experiments.E052_post_unlock_rebound discovery|validation
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E023_perp_listing_event import clustered_t
from research.experiments.E038_unlock_event_study import WIN, perp_first, select
from src.data.xs_panel import build

ROOT = Path(__file__).resolve().parents[2]


def run(partition="discovery"):
    assert partition in ("discovery", "validation")
    E = pd.read_parquet(ROOT / "data/processed/unlock_events.parquet")
    X = build(top_n=200, rank_min=1, symbols="all")
    R, U = X["R"], X["U"]
    AB = R.sub(R.where(U).mean(axis=1), axis=0)
    first_spot = {c: R[c].first_valid_index() for c in R.columns if R[c].first_valid_index() is not None}
    pf = perp_first()
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    rows = []
    for kind in ("SELLER", "OTHER"):
        for _, r in select(E, kind, lo, hi, first_spot).iterrows():
            if r.ticker not in AB.columns or r.day not in AB.index:
                continue
            i0 = AB.index.get_loc(r.day)
            if i0 + 36 >= len(AB):
                continue
            a = AB[r.ticker]

            def car(s, e):
                seg = a.iloc[i0 + s: i0 + e + 1]
                return float(seg.sum()) if seg.notna().sum() >= 0.8 * (e - s + 1) else np.nan

            rows.append(dict(kind=kind, ticker=r.ticker, month=r.day.strftime("%Y-%m"), car=car(6, 35), car_6_20=car(6, 20),
                             shortable=bool(r.ticker in pf and (r.day - pf[r.ticker]).days >= 30)))
    D = pd.DataFrame(rows)

    def blk(g, col="car"):
        g = g[g[col].notna()]
        if len(g) < 5:
            return dict(n=len(g))
        m, t = clustered_t(g[col] * 100, g.month)
        return dict(n=len(g), mean_pct=round(float(m), 2), t=round(float(t), 2), median_pct=round(float(g[col].median() * 100), 2))

    res = {"partition": partition, "primary": blk(D), "car_6_20": blk(D, "car_6_20"),
           "shortable": blk(D[D.shortable]), "not_shortable": blk(D[~D.shortable]),
           "SELLER": blk(D[D.kind == "SELLER"]), "OTHER": blk(D[D.kind == "OTHER"])}
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E052_{partition}_results.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
