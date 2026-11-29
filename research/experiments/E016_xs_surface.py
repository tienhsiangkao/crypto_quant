"""E016 — Cross-sectional spot predictability surface (DISCOVERY 2018-03..2022-12).

Fama-MacBeth: each day d, regress forward return over H days (raw-demeaned or BTC-residual) of
universe members on rank-centred past return over L days (same type), skipping S days.
L in {1,3,7,14,30,60}, H in {1,3,7,14}, skip in {0,1} for L >= 7 (skip=0 for L < 7),
types {raw, resid}. NW t (lag 2H). Search breadth recorded in results.
Also: decile spread (top-bottom) mean forward return for each cell.
Reproduce: python -m research.experiments.E016_xs_surface
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.data.store import DISCOVERY_END
from src.data.xs_panel import build
from src.statistics.core import nw_se_mean
from src.statistics.plotstyle import DIVERGING, plt

ROOT = Path(__file__).resolve().parents[2]
LS, HS = [1, 3, 7, 14, 30, 60], [1, 3, 7, 14]


def fm(sig, fwd, U, H, start, end):
    d_idx = sig.index[(sig.index >= start) & (sig.index < end)]
    bs = []
    for d in d_idx[::1]:
        m = U.loc[d] & sig.loc[d].notna() & fwd.loc[d].notna()
        if m.sum() < 15:
            continue
        x = sig.loc[d][m].rank(pct=True) - 0.5
        y = fwd.loc[d][m]
        y = y - y.mean()
        bs.append((d, float((x * y).sum() / (x * x).sum())))
    b = pd.Series(dict(bs))
    return b


def main():
    X = build()
    U = X["U"]
    res = {"n_symbols_ever": int(U.any().sum()), "avg_universe": float(U.sum(axis=1)[U.index >= "2018-03-01"].mean()), "cells": {}}
    start, end = pd.Timestamp("2018-03-01", tz="UTC"), DISCOVERY_END
    figs = {}
    for typ, Rm in (("raw", X["R"]), ("resid", X["E"])):
        cs = Rm.fillna(0).cumsum().where(Rm.notna() | Rm.isna())  # cumulative log return
        cs = Rm.fillna(0.0).cumsum()
        T = np.full((len(LS) * 2, len(HS)), np.nan)
        labels = []
        row = 0
        for L in LS:
            for skip in ((0,) if L < 7 else (0, 1)):
                sig = cs.shift(skip) - cs.shift(skip + L)
                sig = sig.where(Rm.notna())
                labels.append(f"L{L}s{skip}")
                for j, H in enumerate(HS):
                    fwd = (cs.shift(-H) - cs)
                    # forward window must not cross the partition end
                    b = fm(sig, fwd, U, H, start, end - pd.Timedelta(days=H))
                    t = b.mean() / nw_se_mean(b.values, 2 * H)
                    T[row, j] = t
                    res["cells"][f"{typ}_L{L}_s{skip}_H{H}"] = dict(mean_slope_bp=1e4 * b.mean(), t=float(t), n_days=len(b),
                                                                   frac_pos=float((b > 0).mean()))
                row += 1
        figs[typ] = (T[:row], labels)
        print(typ, "done", flush=True)
    res["search_breadth"] = len(res["cells"])
    fig, axs = plt.subplots(1, 2, figsize=(11, 5))
    for ax, (typ, (T, labels)) in zip(axs, figs.items()):
        ax.imshow(T, cmap=DIVERGING, vmin=-4, vmax=4, aspect="auto")
        for i in range(T.shape[0]):
            for j in range(T.shape[1]):
                ax.text(j, i, f"{T[i, j]:+.1f}", ha="center", va="center", fontsize=7)
        ax.set_xticks(range(len(HS)))
        ax.set_xticklabels([f"H{h}d" for h in HS])
        ax.set_yticks(range(len(labels)))
        ax.set_yticklabels(labels)
        ax.set_title(f"X-section FM t-stat, {typ} returns (red = momentum)")
        ax.grid(False)
    fig.tight_layout()
    fig.savefig(ROOT / "figures/E016_xs_surface.png")
    (ROOT / "research/experiments/E016_results.json").write_text(json.dumps(res, indent=1, default=float))
    top = sorted(res["cells"].items(), key=lambda kv: -abs(kv[1]["t"]))[:12]
    for k, v in top:
        print(k, {a: round(b, 3) for a, b in v.items()})


if __name__ == "__main__":
    main()
