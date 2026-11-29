"""E010 — Mechanism tests for H003 (MN001 predictions 1 & 4), DISCOVERY 2018-2022 only.
(1) slope of y_H on z_L by decile of sigma_t relative to its trailing 90d median (L=H in {1,4}).
(4) asymmetry: in high-vol hours, E[y_1 | z_1 > +1] vs E[y_1 | z_1 < -1].
Reproduce: python -m research.experiments.E010_regime_mechanism
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from src.data.store import DISCOVERY_END, load
from src.signals.hourly import fwd_sum, hourly_returns, sigma, slope, window_sum
from src.statistics.plotstyle import ASSET_COLOR, INK2, plt

ROOT = Path(__file__).resolve().parents[2]
res = {}
fig, axs = plt.subplots(1, 2, figsize=(10, 3.5))
for a in ["BTCUSDT", "ETHUSDT", "ETHBTC"]:
    df = load("spot", a, "1m", until="discovery")
    r = hourly_returns(df[df.index >= "2017-10-01"])
    keep = np.asarray(r.index >= "2018-01-01")
    rv = r.values
    sig = sigma(rv)
    rel = sig / pd.Series(sig).rolling(24 * 90, min_periods=24 * 30).median().values
    dec = pd.qcut(pd.Series(rel[keep]), 10, labels=False).values
    o = {}
    for L in (1, 4):
        z = (window_sum(rv, L) / (sig * np.sqrt(L)))[keep]
        y = (fwd_sum(rv, L) / (sig * np.sqrt(L)))[keep]
        o[f"L{L}"] = [round(slope(y, z, dec == d), 4) for d in range(10)]
    z1 = (rv / sig)[keep]
    y1 = (fwd_sum(rv, 1) / sig)[keep]
    hv = dec >= 7
    o["highvol_after_up"] = float(np.nanmean(y1[hv & (z1 > 1)]))
    o["highvol_after_down"] = float(np.nanmean(y1[hv & (z1 < -1)]))
    o["lowvol_after_up"] = float(np.nanmean(y1[(dec <= 2) & (z1 > 1)]))
    o["lowvol_after_down"] = float(np.nanmean(y1[(dec <= 2) & (z1 < -1)]))
    o["n_hv_up"], o["n_hv_down"] = int((hv & (z1 > 1)).sum()), int((hv & (z1 < -1)).sum())
    o["spearman_decile_vs_slope_L1"] = float(pd.Series(o["L1"]).corr(pd.Series(range(10)), method="spearman"))
    o["spearman_decile_vs_slope_L4"] = float(pd.Series(o["L4"]).corr(pd.Series(range(10)), method="spearman"))
    res[a] = o
    print(a, json.dumps(o))
    axs[0].plot(range(1, 11), o["L1"], marker="o", ms=3, color=ASSET_COLOR[a], label=a)
    axs[1].plot(range(1, 11), o["L4"], marker="o", ms=3, color=ASSET_COLOR[a])
for ax, t in zip(axs, ("L = H = 1h", "L = H = 4h")):
    ax.axhline(0, color=INK2, lw=0.8)
    ax.set_xlabel("decile of sigma_t / trailing-90d median (1 = calmest)")
    ax.set_title(f"predictive slope by vol decile, {t}")
axs[0].legend(fontsize=7)
fig.tight_layout()
fig.savefig(ROOT / "figures/E010_slope_by_vol_decile.png")
(ROOT / "research/experiments/E010_results.json").write_text(json.dumps(res, indent=1))
