"""E002 — Is the linear return dependence seen in E001 real or a heavy-tail artifact?

Null model: wild sign-flip bootstrap r*_t = s_t |r_t|, s_t iid ±1. This preserves the exact
volatility path, heavy tails and |r| clustering, and destroys only sign dependence — the
correct null for linear predictability under GARCH-like heteroskedasticity.
Robust statistic: ACF of volatility-standardized returns u_t = r_t / sigma_{t-1} (EWMA of past
squared returns), clipped at ±6, which equal-weights calm and turbulent periods.

DISCOVERY partition only.  Reproduce: python -m research.experiments.E002_robust_dependence
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.data.store import load
from src.statistics.core import resample_ohlcv
from src.statistics.plotstyle import ASSET_COLOR, INK2, plt

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ["BTCUSDT", "ETHUSDT", "ETHBTC"]


def acf_mat(x, lags):
    u = x - x.mean()
    d = u @ u
    return np.array([(u[k:] @ u[:-k]) / d for k in lags])


def std_returns(r: pd.Series, halflife_bars: float) -> pd.Series:
    v = (r ** 2).ewm(halflife=halflife_bars, min_periods=int(3 * halflife_bars)).mean().shift(1)
    return (r / np.sqrt(v)).clip(-6, 6)


def signflip_band(x, lags, n=300, seed=0):
    rng = np.random.default_rng(seed)
    a = np.abs(x)
    out = np.empty((n, len(lags)))
    for i in range(n):
        out[i] = acf_mat(a * rng.choice([-1.0, 1.0], len(a)), lags)
    return np.quantile(out, [0.025, 0.975], axis=0)


def main():
    res = {}
    fig, axs = plt.subplots(2, 3, figsize=(12, 6))
    for j, a in enumerate(ASSETS):
        df = load("spot", a, "1m", until="discovery")
        b = resample_ohlcv(df, "1h")
        r = np.log(b.close).diff().where(b["cov"] >= 0.9)
        u = std_returns(r, 24 * 3)
        lags = np.arange(1, 49)
        rr = r.dropna().values
        uu = u.dropna().values
        a_raw = acf_mat(rr, lags)
        band_raw = signflip_band(rr, lags)
        a_std = acf_mat(uu, lags)
        band_std = signflip_band(uu, lags)
        by_year = {}
        for y in range(2018, 2023):
            uy = u[u.index.year == y].dropna().values
            by_year[y] = {"lag1": float(acf_mat(uy, [1])[0]), "lag2": float(acf_mat(uy, [2])[0]),
                          "lag24": float(acf_mat(uy, [24])[0]), "n": len(uy)}
        # which observations drive the raw lag-24 coefficient?
        rs = pd.Series(rr - rr.mean(), index=r.dropna().index)
        contrib = (rs * rs.shift(24)).dropna()
        top = contrib.abs().sort_values(ascending=False)
        share_top20 = float(contrib[top.index[:20]].sum() / contrib.sum())
        res[a] = dict(acf_raw={int(k): float(v) for k, v in zip(lags, a_raw)},
                      band_raw_lag24=band_raw[:, 23].tolist(), band_raw_lag1=band_raw[:, 0].tolist(),
                      acf_std={int(k): float(v) for k, v in zip(lags, a_std)},
                      band_std_lag1=band_std[:, 0].tolist(), by_year_std=by_year,
                      lag24_share_of_top20_products=share_top20,
                      lag24_top5=[str(t) for t in top.index[:5]],
                      n_raw_outside_band=int(((a_raw < band_raw[0]) | (a_raw > band_raw[1])).sum()),
                      n_std_outside_band=int(((a_std < band_std[0]) | (a_std > band_std[1])).sum()))
        for row, (ac, band, lab) in enumerate(((a_raw, band_raw, "raw"), (a_std, band_std, "vol-standardized"))):
            ax = axs[row, j]
            ax.fill_between(lags, band[0], band[1], color="#e4e3df", lw=0, label="sign-flip null 95%")
            ax.plot(lags, ac, marker="o", ms=3, color=ASSET_COLOR[a])
            ax.axhline(0, color=INK2, lw=0.8)
            ax.set_title(f"{a} 1h ACF, {lab}")
            ax.set_xlabel("lag (hours)")
        print(a, json.dumps({k: res[a][k] for k in ("n_raw_outside_band", "n_std_outside_band", "lag24_share_of_top20_products")}), flush=True)
    axs[0, 0].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(ROOT / "figures/E002_acf_signflip.png")
    (ROOT / "research/experiments/E002_results.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
