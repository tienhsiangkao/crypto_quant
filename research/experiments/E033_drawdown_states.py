"""E033 — H019 (descriptive): forward returns conditional on drawdown from ATH and 200-day-MA state.
Series: BTC, ETH (spot 00:00 daily, 2018-01..2024-12; holdout excluded) and the equal-weight top-50.
Forward horizons 30/90/180 days (log). Reports mean, median, P(<0), n days and n independent episodes
(an episode = a maximal run of consecutive days in the same bucket).
Reproduce: python -m research.experiments.E033_drawdown_states
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from src.data.xs_panel import build

ROOT = Path(__file__).resolve().parents[2]
X = build(top_n=50, rank_min=1, symbols="all")
P, R, U = X["P"], X["R"], X["U"]
ew = np.exp(R.where(U).mean(axis=1).fillna(0).cumsum())
series = {"BTC": P["BTCUSDT"], "ETH": P["ETHUSDT"], "EW_top50": ew}
res = {}
for name, s in series.items():
    s = s[(s.index >= "2018-01-01") & (s.index < "2025-01-01")].ffill()
    dd = 1 - s / s.cummax()
    above = s > s.rolling(200).mean()
    buckets = pd.cut(dd, [-0.01, 0.2, 0.5, 0.8, 1.0], labels=["0-20%", "20-50%", "50-80%", ">80%"])
    out = {}
    for H in (30, 90, 180):
        f = np.log(s.shift(-H) / s)
        for key, grp in (("dd", buckets), ("ma200", above.map({True: "above", False: "below"}).where(s.rolling(200).mean().notna()))):
            for b in grp.dropna().unique():
                m = (grp == b) & f.notna()
                if m.sum() < 20:
                    continue
                episodes = int((m.astype(int).diff() == 1).sum() + int(m.iloc[0]))
                out.setdefault(f"{key}:{b}", {})[f"H{H}"] = dict(mean=round(float(f[m].mean()), 3), median=round(float(f[m].median()), 3),
                                                                p_neg=round(float((f[m] < 0).mean()), 2), n_days=int(m.sum()), episodes=episodes)
    res[name] = out
print(json.dumps(res, indent=1))
(ROOT / "research/experiments/E033_results.json").write_text(json.dumps(res, indent=1))
