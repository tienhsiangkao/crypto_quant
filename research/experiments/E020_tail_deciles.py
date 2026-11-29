"""E020 — Decile decomposition of the H007 composite in the long tail (volume ranks 51-200).
Statistic for H009 (secondary): mean demeaned 7d BTC-residual forward return of the top decile.
Partition: discovery (2019-06..2022-12) | validation (2023-24).
Reproduce: python -m research.experiments.E020_tail_deciles discovery
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from research.experiments.E017_xs_mom_robustness import H, composite
from src.data.store import DISCOVERY_END, HOLDOUT_START
from src.data.xs_panel import build
from src.statistics.core import nw_se_mean

ROOT = Path(__file__).resolve().parents[2]


def main(partition="discovery"):
    start, end = {"discovery": (pd.Timestamp("2019-06-01", tz="UTC"), DISCOVERY_END),
                  "validation": (DISCOVERY_END, HOLDOUT_START)}[partition]
    X = build(top_n=200, rank_min=51, symbols="all")
    E, U, R = X["E"], X["U"], X["R"]
    S = composite(E, U)
    cs = E.fillna(0).cumsum()
    Y = cs.shift(-H) - cs
    rows = []
    for d in S.index[(S.index >= start) & (S.index < end - pd.Timedelta(days=H + 1))]:
        m = U.loc[d] & S.loc[d].notna() & Y.loc[d].notna()
        if m.sum() < 30:
            continue
        q = pd.qcut(S.loc[d][m].rank(method="first"), 10, labels=False)
        y = Y.loc[d][m] - Y.loc[d][m].mean()
        rows.append([d] + [y[q == k].mean() for k in range(10)] + [y[q == 9].median(), y[q == 0].median()])
    D = pd.DataFrame(rows, columns=["d"] + [f"q{k}" for k in range(10)] + ["med9", "med0"]).set_index("d")
    res = {"partition": partition, "n_days": len(D),
           "decile_mean_bp": (1e4 * D[[f"q{k}" for k in range(10)]].mean()).round(1).to_dict(),
           "winner_decile": dict(mean_bp=float(1e4 * D.q9.mean()), t=float(D.q9.mean() / nw_se_mean(D.q9.values, 2 * H)),
                                 median_of_medians_bp=float(1e4 * D.med9.mean())),
           "loser_decile": dict(mean_bp=float(1e4 * D.q0.mean()), t=float(D.q0.mean() / nw_se_mean(D.q0.values, 2 * H))),
           "winner_by_year_bp": {int(y): round(float(1e4 * g.mean()), 1) for y, g in D.q9.groupby(D.index.year)}}
    print(json.dumps(res, indent=1, default=float))
    (ROOT / f"research/experiments/E020_{partition}_results.json").write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "discovery")
