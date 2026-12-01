"""E062 — H047: turn-of-month effect (last day + first three days) in BTC, ETH and the top-200 market."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

import src  # noqa: F401
from src.data.store import LOG
from src.data.xs_panel import build

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2017-09-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01"),
       "holdout": ("2025-01-01", "2026-11-01")}
COST = 5e-4


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_1h_all_universe\tH047 final holdout test (registry)\n")
    X = build(top_n=200, rank_min=1, symbols="all", include_holdout=ho)
    R, U = X["R"], X["U"]
    series = {"BTC": R["BTCUSDT"], "ETH": R["ETHUSDT"], "TOP200": R.where(U).mean(axis=1)}
    res = {"partition": partition}
    for nm, r in series.items():
        r = r.shift(-1)                       # return of day t = 00:00 t -> 00:00 t+1
        r = r[(r.index >= lo) & (r.index < hi)].dropna()
        d = r.index
        tom = (d.day <= 3) | ((d + pd.Timedelta(days=1)).day == 1)
        a, b = r[tom], r[~tom]
        t = stats.ttest_ind(a, b, equal_var=False)
        out = dict(tom_bp=round(float(a.mean() * 1e4), 1), other_bp=round(float(b.mean() * 1e4), 1), t=round(float(t.statistic), 2),
                   n_tom=len(a), n_other=len(b))
        if nm == "BTC":
            pos = pd.Series(tom.astype(float), index=d)
            pnl = pos * r - COST * pos.diff().abs().fillna(pos.iloc[0])
            out.update(tom_only_ann_pct=round(float(pnl.mean() * 365 * 100), 1), tom_only_sharpe=round(float(pnl.mean() / pnl.std() * np.sqrt(365)), 2),
                       buyhold_ann_pct=round(float(r.mean() * 365 * 100), 1))
        res["primary_BTC" if nm == "BTC" else nm] = out
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E062_{partition}_results.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
