"""E004 — Conditional expectancy surfaces E[R(t,t+H) | R(t-L,t), vol regime], DISCOVERY 2018-2022.

All returns standardized by ex-ante EWMA vol (halflife 72h, hourly bars):
  z_L(t) = R(t-L,t) / (sigma_t sqrt(L)),   y_H(t) = R(t,t+H) / (sigma_t sqrt(H))
Statistic: OLS slope b(L,H) of y_H on z_L (= predictive correlation for unit-variance vars),
HAC (Newey-West, lags = L+H) t-stat. Also by vol regime (sigma_t vs trailing 90d median) and
by quintile of z_L (nonlinearity). Search breadth: 8 L x 6 H x 3 assets x (1 + 2 regimes) = 432 cells.

Reproduce: python -m research.experiments.E004_cond_expectancy
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.data.store import load
from src.statistics.core import nw_se_mean, resample_ohlcv
from src.statistics.plotstyle import DIVERGING, plt

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ["BTCUSDT", "ETHUSDT", "ETHBTC"]
LS = [1, 4, 12, 24, 72, 168, 336, 720]
HS = [1, 4, 12, 24, 72, 168]


def hourly(a, start="2018-01-01"):
    df = load("spot", a, "1m", until="discovery")
    b = resample_ohlcv(df[df.index >= "2017-11-01"], "1h")
    lp = np.log(b.close).ffill()
    r = lp.diff()
    sig = np.sqrt((r ** 2).ewm(halflife=72, min_periods=200).mean())
    out = pd.DataFrame({"lp": lp, "sig": sig, "qv": b.quote_volume})
    return out[out.index >= start]


def slope_t(y, x, lags):
    m = np.isfinite(y) & np.isfinite(x)
    y, x = y[m], x[m]
    x = x - x.mean()
    b = (x @ (y - y.mean())) / (x @ x)
    # NW s.e. of slope via score x*(y - b x)
    e = (y - y.mean()) - b * x
    se = nw_se_mean(x * e, lags) * len(x) / (x @ x)
    return b, b / se, len(x)


def main():
    res = {}
    fig, axs = plt.subplots(3, 3, figsize=(13, 10))
    for i, a in enumerate(ASSETS):
        h = hourly(a)
        lp, sig = h.lp.values, h.sig.values
        volreg = (h.sig > h.sig.rolling(24 * 90, min_periods=24 * 30).median()).values  # high-vol flag
        res[a] = {}
        B = {k: np.full((len(LS), len(HS)), np.nan) for k in ("all", "lowvol", "highvol")}
        T = {k: np.full((len(LS), len(HS)), np.nan) for k in ("all", "lowvol", "highvol")}
        for li, L in enumerate(LS):
            z = (lp - np.roll(lp, L)) / (sig * np.sqrt(L))
            z[:L] = np.nan
            for hi, H in enumerate(HS):
                y = (np.roll(lp, -H) - lp) / (sig * np.sqrt(H))
                y[-H:] = np.nan
                for k, msk in (("all", np.ones_like(volreg)), ("lowvol", ~volreg), ("highvol", volreg)):
                    b, t, n = slope_t(y[msk], z[msk], L + H)
                    B[k][li, hi], T[k][li, hi] = b, t
                # quintile profile (all)
                q = pd.qcut(pd.Series(z), 5, labels=False)
                prof = pd.Series(y).groupby(q).mean().round(4).tolist()
                res[a][f"L{L}_H{H}"] = dict(b=B["all"][li, hi], t=T["all"][li, hi], b_low=B["lowvol"][li, hi],
                                            t_low=T["lowvol"][li, hi], b_high=B["highvol"][li, hi],
                                            t_high=T["highvol"][li, hi], quintile_mean_y=prof)
        for j, k in enumerate(("all", "lowvol", "highvol")):
            ax = axs[i, j]
            im = ax.imshow(T[k], cmap=DIVERGING, vmin=-4, vmax=4, aspect="auto")
            for li in range(len(LS)):
                for hi in range(len(HS)):
                    ax.text(hi, li, f"{B[k][li, hi]:+.3f}\n({T[k][li, hi]:+.1f})", ha="center", va="center", fontsize=6)
            ax.set_xticks(range(len(HS)))
            ax.set_xticklabels([f"{x}h" for x in HS])
            ax.set_yticks(range(len(LS)))
            ax.set_yticklabels([f"{x}h" for x in LS])
            ax.set_xlabel("forward horizon H")
            ax.set_ylabel("lookback L")
            ax.set_title(f"{a} — {k}: slope (NW t)")
            ax.grid(False)
        print(a, "done", flush=True)
    fig.colorbar(im, ax=axs, shrink=0.5, label="NW t-stat (red = momentum, blue = reversal)")
    fig.savefig(ROOT / "figures/E004_surface.png")
    (ROOT / "research/experiments/E004_results.json").write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
