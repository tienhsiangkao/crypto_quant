"""E017 — Robustness of the cross-sectional residual momentum composite (DISCOVERY 2018-03..2022-12).

Composite signal (defined once, not optimized): S_i,d = mean over L in {3,7,14,30} of
rank_pct(residual log return over (d-L, d]) within the universe; target = residual return over (d, d+7].
Checks: FM slope by year; winsorized targets (1/99% per day); decile spread D10-D1; excluding the
top-5 contributing coins; raw vs residual target; with 1-day execution delay (target (d+1, d+8]).
Reproduce: python -m research.experiments.E017_xs_mom_robustness
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.data.store import DISCOVERY_END, HOLDOUT_START
from src.data.xs_panel import build
from src.statistics.core import nw_se_mean

ROOT = Path(__file__).resolve().parents[2]
LS, H = (3, 7, 14, 30), 7


def composite(E, U):
    cs = E.fillna(0.0).cumsum()
    ranks = []
    for L in LS:
        s = (cs - cs.shift(L)).where(E.notna() & U)
        ranks.append(s.rank(axis=1, pct=True))
    return sum(ranks) / len(ranks)


def fm_series(S, Y, U, start, end, winsor=False):
    out = {}
    for d in S.index[(S.index >= start) & (S.index < end)]:
        m = U.loc[d] & S.loc[d].notna() & Y.loc[d].notna()
        if m.sum() < 15:
            continue
        x = S.loc[d][m].rank(pct=True) - 0.5
        y = Y.loc[d][m]
        if winsor:
            y = y.clip(y.quantile(0.01), y.quantile(0.99))
        y = y - y.mean()
        out[d] = float((x * y).sum() / (x * x).sum())
    return pd.Series(out)


def summ(b, lag=2 * H):
    return dict(mean_bp=round(1e4 * b.mean(), 1), t=round(float(b.mean() / nw_se_mean(b.values, lag)), 2), n=len(b))


def main(partition="discovery"):
    ho = partition == "holdout"
    if ho:
        from src.data.store import LOG
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_1h_universe\tH007 final holdout test (registry)\n")
    X = build(include_holdout=ho)
    E, R, U = X["E"], X["R"], X["U"]
    S = composite(E, U)
    csE, csR = E.fillna(0.0).cumsum(), R.fillna(0.0).cumsum()
    YE = csE.shift(-H) - csE
    YR = csR.shift(-H) - csR
    YE_d1 = csE.shift(-(H + 1)) - csE.shift(-1)
    start, end = {"discovery": (pd.Timestamp("2018-03-01", tz="UTC"), DISCOVERY_END),
                  "validation": (DISCOVERY_END, HOLDOUT_START),
                  "holdout": (HOLDOUT_START, pd.Timestamp("2026-11-01", tz="UTC"))}[partition]
    end = end - pd.Timedelta(days=H + 1)
    res = {}
    b = fm_series(S, YE, U, start, end)
    res["primary_resid"] = summ(b)
    res["by_year"] = {int(y): summ(g) for y, g in b.groupby(b.index.year)}
    res["winsorized"] = summ(fm_series(S, YE, U, start, end, winsor=True))
    res["raw_target"] = summ(fm_series(S, YR, U, start, end))
    res["delay_1d"] = summ(fm_series(S, YE_d1, U, start, end))
    # decile spread
    sp = []
    for d in S.index[(S.index >= start) & (S.index < end)]:
        m = U.loc[d] & S.loc[d].notna() & YE.loc[d].notna()
        if m.sum() < 20:
            continue
        q = pd.qcut(S.loc[d][m].rank(method="first"), 10, labels=False)
        y = YE.loc[d][m]
        sp.append((d, y[q == 9].mean() - y[q == 0].mean(), y[q == 9].median() - y[q == 0].median()))
    sp = pd.DataFrame(sp, columns=["d", "mean", "median"]).set_index("d")
    res["decile_spread_7d"] = dict(mean_bp=round(1e4 * sp["mean"].mean(), 1), t=round(float(sp["mean"].mean() / nw_se_mean(sp["mean"].values, 2 * H)), 2),
                                   median_of_medians_bp=round(1e4 * sp["median"].mean(), 1))
    # coin-level contribution: drop top-5 contributors
    contrib = {}
    for d in S.index[(S.index >= start) & (S.index < end)][::7]:
        m = U.loc[d] & S.loc[d].notna() & YE.loc[d].notna()
        if m.sum() < 15:
            continue
        x = S.loc[d][m].rank(pct=True) - 0.5
        y = YE.loc[d][m] - YE.loc[d][m].mean()
        for s, v in (x * y).items():
            contrib[s] = contrib.get(s, 0) + v
    top5 = [s for s, _ in sorted(contrib.items(), key=lambda kv: -kv[1])[:5]]
    U2 = U.copy()
    U2[top5] = False
    res["excluding_top5_contributors"] = dict(coins=top5, **summ(fm_series(S, YE, U2, start, end)))
    print(json.dumps(res, indent=1, default=float))
    (ROOT / f"research/experiments/E017_{partition}_results.json").write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    import sys
    main(sys.argv[1] if len(sys.argv) > 1 else "discovery")
