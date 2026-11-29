"""E013 — H003 sensitivity to the volatility estimator (DISCOVERY 2018-2022 only, descriptive).
Grid: EWMA halflife {12, 24, 72, 168, 336}h x regime-median window {30, 90, 180} days.
Reproduce: python -m research.experiments.E013_h003_estimator_sensitivity
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from src.data.store import load
from src.signals.hourly import H003_CELLS, fwd_sum, hourly_returns, slope, window_sum

ROOT = Path(__file__).resolve().parents[2]
res = {}
for a in ["BTCUSDT", "ETHUSDT", "ETHBTC"]:
    df = load("spot", a, "1m", until="discovery")
    r = hourly_returns(df[df.index >= "2017-06-01"])
    keep = np.asarray(r.index >= "2018-01-01")
    rv = r.values
    grid = {}
    for hl in (12, 24, 72, 168, 336):
        sig = np.sqrt(pd.Series(rv ** 2).ewm(halflife=hl, min_periods=hl).mean().values)
        for win in (30, 90, 180):
            hv = sig > pd.Series(sig).rolling(24 * win, min_periods=24 * 20).median().values
            d = []
            for L, H in H003_CELLS:
                z = (window_sum(rv, L) / (sig * np.sqrt(L)))[keep]
                y = (fwd_sum(rv, H) / (sig * np.sqrt(H)))[keep]
                h = hv[keep]
                d.append(slope(y, z, ~h) - slope(y, z, h))
            grid[f"hl{hl}_w{win}"] = round(float(np.mean(d)), 4)
    res[a] = grid
    print(a, grid)
pooled = {k: round(np.mean([res[a][k] for a in res]), 4) for k in res["BTCUSDT"]}
res["pooled"] = pooled
print("pooled", pooled, "min", min(pooled.values()), "max", max(pooled.values()))
(ROOT / "research/experiments/E013_results.json").write_text(json.dumps(res, indent=1))
