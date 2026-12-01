"""E071 — H053: simple-return age / IVOL / composite books split by the H020 leverage regime at formation.

Reproduce: python -m research.experiments.E071_books_by_regime discovery|validation
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E034_dormancy import regime
from research.experiments.E069_simple_return_books import rows_for
from src.data.xs_panel import build
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2020-02-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01")}
COST = 0.0015


def book_series(D, col):
    out, prev = {}, {}
    for m, g in D.groupby("month"):
        if len(g) < 20:
            continue
        q = g[col].rank(pct=True)
        L, S = g[q > 0.8], g[q <= 0.2]
        w = {**{k: 1 / len(L) for k in L.ticker}, **{k: -1 / len(S) for k in S.ticker}}
        turn = sum(abs(w.get(k, 0) - prev.get(k, 0)) for k in set(w) | set(prev))
        out[m] = L.simple.mean() - S.simple.mean() - COST * turn
        prev = w
    return pd.Series(out)


def summ(x):
    x = np.asarray(x, float)
    if len(x) < 3:
        return dict(months=len(x), mean_pct=round(float(np.mean(x) * 100), 2) if len(x) else None)
    return dict(months=len(x), mean_pct=round(float(x.mean() * 100), 2), t=round(float(nw_tstat(x, 3)), 2),
                median_pct=round(float(np.median(x) * 100), 2), worst_pct=round(float(x.min() * 100), 1))


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    lev = regime()
    D = rows_for(build(top_n=200, rank_min=1, symbols="all"), lo, hi)
    res = {"partition": partition}
    for nm, col in (("composite", "comp"), ("age", "logage"), ("low_ivol", "negivol")):
        b = book_series(D, col)
        on = lev.reindex(b.index) >= 0.15
        gated = b.where(~on, 0.0)
        res[nm] = {"off": summ(b[~on]), "on": summ(b[on]), "all": summ(b),
                   "gated_sharpe": round(float(gated.mean() / gated.std(ddof=1) * np.sqrt(12)), 2),
                   "gated_mean_pct": round(float(gated.mean() * 100), 2)}
        if nm == "composite":
            res["on_months"] = [m.strftime("%Y-%m") for m in b.index[on.values]]
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E071_{partition}_results.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
