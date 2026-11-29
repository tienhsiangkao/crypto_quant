"""E019 — H008: H007 composite momentum in the long tail (volume ranks 51-200) vs top-50.

Frozen H007 code (E017 composite + FM slope), only the universe rank window differs.
Partition: discovery (descriptive, 2018-03..2022-12) | validation (registered test, 2023-24).
Reproduce: python -m research.experiments.E019_longtail_momentum discovery
"""
import json
import sys
from pathlib import Path

import pandas as pd

from research.experiments.E017_xs_mom_robustness import H, composite, fm_series, summ
from src.data.store import DISCOVERY_END, HOLDOUT_START
from src.data.xs_panel import build

ROOT = Path(__file__).resolve().parents[2]


def main(partition="discovery"):
    start, end = {"discovery": (pd.Timestamp("2018-03-01", tz="UTC"), DISCOVERY_END),
                  "validation": (DISCOVERY_END, HOLDOUT_START)}[partition]
    end = end - pd.Timedelta(days=H + 1)
    res = {"partition": partition}
    for name, lo, hi in (("top50", 1, 50), ("tail51_200", 51, 200), ("tail51_100", 51, 100), ("tail101_200", 101, 200)):
        X = build(top_n=hi, rank_min=lo, symbols="all")
        E, U = X["E"], X["U"]
        S = composite(E, U)
        cs = E.fillna(0.0).cumsum()
        Y = cs.shift(-H) - cs
        b = fm_series(S, Y, U, start, end)
        bw = fm_series(S, Y, U, start, end, winsor=True)
        res[name] = dict(**summ(b), winsorized=summ(bw), avg_n=float(U.loc[start:end].sum(axis=1).mean()),
                         by_year={int(y): summ(g) for y, g in b.groupby(b.index.year)})
        print(name, json.dumps(res[name]), flush=True)
    (ROOT / f"research/experiments/E019_{partition}_results.json").write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "discovery")
