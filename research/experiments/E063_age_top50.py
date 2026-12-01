"""E063 — H041d: age factor within the top-50 liquid coins (discovery and validation; holdout spent).

Reproduce: python -m research.experiments.E063_age_top50
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E044_listing_drift import first_day
from research.experiments.E048_price_and_illiquidity import fm
from src.data.xs_panel import build
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]


def run():
    X = build(top_n=200, rank_min=1, symbols="all")
    R, U200, qv30 = X["R"], X["U"], X["qv30"]
    U50 = U200 & (qv30.where(U200).rank(axis=1, ascending=False) <= 50)
    AB = R.sub(R.where(U200).mean(axis=1), axis=0)
    first = {s: first_day("spot", s, False) for s in R.columns}
    out = {}
    for part, (lo, hi) in {"discovery": ("2019-07-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01")}.items():
        months = pd.date_range(lo, hi, freq="MS", tz="UTC")
        rows = []
        for d, nxt in zip(months[:-1], months[1:]):
            seg = AB.loc[(AB.index > d) & (AB.index <= nxt)]
            for t in U50.columns[U50.loc[d]]:
                if first.get(t) is None or seg[t].notna().mean() < 0.8:
                    continue
                rows.append(dict(month=d, ticker=t, ret=float(seg[t].sum()), logage=float(np.log(max((d - first[t]).days, 1)))))
        D = pd.DataFrame(rows)
        b = fm(D, ["logage"])["logage"]
        qs = []
        for m, g in D.groupby("month"):
            if len(g) < 20:
                continue
            q = g.logage.rank(pct=True)
            qs.append(g.ret[q > 0.8].mean() - g.ret[q <= 0.2].mean())
        qs = np.array(qs)
        out[part] = dict(months=len(b), coins=round(float(D.groupby("month").size().mean()), 1), slope_pct=round(float(b.mean() * 100), 2),
                         t=round(float(nw_tstat(b.values, 3)), 2), quintile_pct=round(float(qs.mean() * 100), 2),
                         quintile_t=round(float(nw_tstat(qs, 3)), 2))
    print(json.dumps(out, indent=1))
    (ROOT / "research/experiments/E063_age_top50_results.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    run()
