"""E082 — H064: alt-season persistence — the EW altcoin basket's trend against BTC continues (spec: REGISTRY H064).

Reproduce: python -m research.experiments.E082_alt_season discovery|validation|holdout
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
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2019-07-01", "2022-11-28"), "validation": ("2023-01-02", "2024-12-02"), "holdout": ("2025-01-06", "2026-09-28")}
CB, CC = 15e-4, 5e-4


def series(top, ho):
    X = build(top_n=top, rank_min=1, symbols="all", include_holdout=ho, hold_only_symbols=ho)
    U, R, P = X["U"], X["R"], X["P"]
    mem = U.shift(1, fill_value=False)
    a = R.where(mem).mean(axis=1)
    simple_a = np.expm1(R).where(mem).mean(axis=1)      # daily EW simple return of the basket (rebalanced daily)
    b = R["BTCUSDT"]
    return a, b, simple_a, np.expm1(b)


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_1h top-50/top-200 panel\tH064 final holdout test (registry)\n")
    res = {"partition": partition}
    for top in (50, 200):
        a, b, sa, sb = series(top, ho)
        s = a - b
        D = pd.DataFrame({"s": s})
        for L in (7, 28, 90):
            D[f"x{L}"] = s.rolling(L, min_periods=L).sum()
        D["y"] = s.shift(-1).rolling(28, min_periods=28).sum().shift(-27)
        mondays = [d for d in D.index if d.weekday() == 0 and lo <= d <= hi]
        W = D.loc[mondays]
        out = {"weeks": int(W.dropna(subset=["x28", "y"]).shape[0]),
               "drift_s_ann_pct": round(float(s.loc[lo:hi + pd.Timedelta(days=28)].mean() * 365 * 100), 1)}
        for L in (28, 7, 90):
            w = W.dropna(subset=[f"x{L}", "y"])
            m = sm.OLS(w.y, sm.add_constant(w[f"x{L}"])).fit(cov_type="HAC", cov_kwds={"maxlags": 8})
            out[f"slope_x{L}"] = dict(coef=round(float(m.params[f"x{L}"]), 3), t=round(float(m.tvalues[f"x{L}"]), 2), r2=round(float(m.rsquared), 3))
        out["by_year"] = {}
        for y, g in W.dropna(subset=["x28", "y"]).groupby(W.dropna(subset=["x28", "y"]).index.year):
            if len(g) > 15:
                m = sm.OLS(g.y, sm.add_constant(g.x28)).fit(cov_type="HAC", cov_kwds={"maxlags": 8})
                out["by_year"][str(y)] = dict(weeks=len(g), coef=round(float(m.params["x28"]), 3), t=round(float(m.tvalues["x28"]), 2))
        # weekly book: position sign(x28) at Monday d, held d+1..d+7 (simple returns)
        pos = np.sign(W.x28)
        rows = []
        prev = 0.0
        for d in W.index:
            wk = slice(d + pd.Timedelta(days=1), d + pd.Timedelta(days=7))
            ra = float(np.prod(1 + sa.loc[wk].fillna(0)) - 1)
            rb = float(np.prod(1 + sb.loc[wk].fillna(0)) - 1)
            p = float(pos.loc[d]) if np.isfinite(pos.loc[d]) else 0.0
            cost = (CB + CC) * abs(p - prev)
            rows.append(dict(week=d, pos=p, gross=p * (ra - rb), net=p * (ra - rb) - cost, spread=ra - rb))
            prev = p
        B = pd.DataFrame(rows).set_index("week")
        mon = B.net.groupby(B.index.to_period("M")).sum()
        out["book"] = dict(net_ann_pct=round(float(B.net.mean() * 52 * 100), 1), t=round(float(nw_tstat(B.net.values, 4)), 2),
                           sharpe=round(float(B.net.mean() / B.net.std() * np.sqrt(52)), 2), worst_month_pct=round(float(mon.min() * 100), 1),
                           share_long_alts=round(float((B.pos > 0).mean()), 3), flips_per_year=round(float((B.pos.diff().abs() > 0).mean() * 52), 1),
                           spread_ann_pct=round(float(B.spread.mean() * 52 * 100), 1))
        res[f"top{top}"] = out
    res["primary"] = res["top50"]["slope_x28"]
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E082_{partition}_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
