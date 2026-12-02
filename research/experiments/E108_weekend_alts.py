"""E108 — H095: altcoins outperform BTC on weekends (spec: REGISTRY H095).

Reproduce: python -m research.experiments.E108_weekend_alts discovery|validation|holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

import src  # noqa: F401
from src.data.store import LOG
from src.data.xs_panel import build

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2019-01-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01"), "holdout": ("2025-01-01", "2026-11-01")}
COST = 0.0015


def spread(top_n, rank_min, ho):
    X = build(top_n=top_n, rank_min=rank_min, symbols="all", include_holdout=ho, hold_only_symbols=ho)
    R, U = X["R"], X["U"]
    alt = R.where(U.shift(1, fill_value=False)).mean(axis=1)      # universe known at the start of the day
    s = (alt - R["BTCUSDT"]).dropna()
    s.index = s.index - pd.Timedelta(days=1)                      # label = the day the return accrues (d 00:00 -> d+1 00:00)
    return s, alt, R["BTCUSDT"]


def reg(s, dummy):
    m = sm.OLS(s.values, sm.add_constant(dummy.astype(float).values)).fit(cov_type="HAC", cov_kwds={"maxlags": 5})
    return dict(days=len(s), diff_bp=round(float(m.params[1] * 1e4), 2), t=round(float(m.tvalues[1]), 2))


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_1h_all_universe\tH095 final holdout test (registry)\n")
    s, alt, btc = spread(50, 1, ho)
    s = s[(s.index >= lo) & (s.index < hi - pd.Timedelta(days=1))]
    wk = pd.Series(s.index.weekday >= 5, index=s.index)
    res = {"partition": partition, "primary": reg(s, wk),
           "weekend_mean_bp": round(float(s[wk].mean() * 1e4), 2), "weekday_mean_bp": round(float(s[~wk].mean() * 1e4), 2),
           "monday": reg(s, pd.Series(s.index.weekday == 0, index=s.index))}
    res["by_year"] = {int(y): reg(g, wk[g.index]) for y, g in s.groupby(s.index.year)}
    t2, _, _ = spread(200, 51, ho)
    t2 = t2[(t2.index >= lo) & (t2.index < hi - pd.Timedelta(days=1))]
    res["alts_51_200"] = reg(t2, pd.Series(t2.index.weekday >= 5, index=t2.index))
    # economics: long EW alts / short BTC Sat 00:00 -> Mon 00:00, simple returns
    a, b = alt.copy(), btc.copy()
    a.index, b.index = a.index - pd.Timedelta(days=1), b.index - pd.Timedelta(days=1)
    pnl = []
    for sat in s.index[s.index.weekday == 5]:
        sun = sat + pd.Timedelta(days=1)
        if sun in a.index and np.isfinite(a.get(sat, np.nan)) and np.isfinite(a.get(sun, np.nan)):
            pnl.append(np.expm1(a[sat] + a[sun]) - np.expm1(b[sat] + b[sun]) - COST)
    pnl = np.array(pnl)
    res["weekend_trade_simple"] = dict(weekends=len(pnl), mean_bp=round(float(pnl.mean() * 1e4), 1), t=round(float(pnl.mean() / pnl.std(ddof=1) * np.sqrt(len(pnl))), 2),
                                       ann_pct=round(float(pnl.mean() * 52 * 100), 1), hit=round(float((pnl > 0).mean()), 3), worst_pct=round(float(pnl.min() * 100), 1))
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E108_{partition}_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
