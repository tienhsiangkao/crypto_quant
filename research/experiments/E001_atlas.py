"""E001 — Phase I statistical atlas of BTCUSDT / ETHUSDT / ETHBTC (Binance spot), DISCOVERY only.

Reproduce:  python -m research.experiments.E001_atlas
Outputs:    research/experiments/E001_results.json, figures/E001_*.png
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from src.data.store import load
from src.statistics.core import acf, hill_tail_index, nw_se_mean, resample_ohlcv, variance_ratio
from src.statistics.plotstyle import ASSET_COLOR, INK2, plt

ROOT = Path(__file__).resolve().parents[2]
FIG = ROOT / "figures"
ASSETS = ["BTCUSDT", "ETHUSDT", "ETHBTC"]
HORIZONS = {"1m": "1min", "5m": "5min", "15m": "15min", "1h": "1h", "4h": "4h", "1d": "1D", "1w": "7D"}
MIN_PER = {"1m": 1, "5m": 5, "15m": 15, "1h": 60, "4h": 240, "1d": 1440, "1w": 10080}


def bars(df1m, rule):
    b = resample_ohlcv(df1m, rule) if rule != "1min" else df1m.assign(cov=df1m.close.notna().astype(float))
    r = np.log(b.close).diff()
    # a return is valid only if both endpoints exist and the bar is >=90% populated
    ok = (b["cov"] >= 0.9) & (b["cov"].shift(1) >= 0.9)
    return b, r.where(ok)


def main():
    res = {"dataset": "binance spot 1m, DISCOVERY partition", "assets": {}}
    rets = {}
    for a in ASSETS:
        df = load("spot", a, "1m", until="discovery")
        out = {"first": str(df.index[0]), "last": str(df.index[-1]), "n_minutes": int(df.close.notna().sum())}
        dist = {}
        rets[a] = {}
        for h, rule in HORIZONS.items():
            b, r = bars(df, rule)
            rets[a][h] = (b, r)
            x = r.dropna().values
            z = (x - x.mean()) / x.std()
            dist[h] = dict(n=len(x), mean_bp=1e4 * x.mean(), std_bp=1e4 * x.std(),
                           ann_vol=x.std() * np.sqrt(525600 / MIN_PER[h]), skew=float(stats.skew(x)),
                           exkurt=float(stats.kurtosis(x)),
                           hill_alpha=hill_tail_index(x, 0.01 if len(x) > 5000 else 0.05),
                           p_abs_z_gt4=float((np.abs(z) > 4).mean()),
                           gauss_p_abs_z_gt4=float(2 * stats.norm.sf(4)))
        # variance scaling: std(h) ~ h^H
        hs = np.array([MIN_PER[h] for h in HORIZONS])
        sd = np.array([dist[h]["std_bp"] for h in HORIZONS])
        out["scaling_H_1m_to_1w"] = float(np.polyfit(np.log(hs), np.log(sd), 1)[0])
        out["scaling_H_1h_to_1w"] = float(np.polyfit(np.log(hs[3:]), np.log(sd[3:]), 1)[0])
        out["distribution"] = dist
        dep = {}
        for h in ["1m", "5m", "1h", "1d"]:
            _, r = rets[a][h]
            x = r.dropna().values
            nl = 30
            dep[h] = dict(acf_r=acf(x, nl)[1:11].round(4).tolist(), acf_abs=acf(np.abs(x), 200)[[1, 5, 10, 50, 100, 200]].round(4).tolist(),
                          se_white=float(1 / np.sqrt(len(x))),
                          vr={q: variance_ratio(x, q) for q in (2, 5, 10, 20)})
        out["dependence"] = dep
        # stability: lag-1 autocorrelation by calendar year
        yr = {}
        for h in ["1m", "1h", "1d"]:
            _, r = rets[a][h]
            yr[h] = {int(y): float(acf(g.dropna().values, 1)[1]) for y, g in r.groupby(r.index.year) if g.notna().sum() > 50}
        out["acf1_by_year"] = yr
        # seasonality (1h bars): mean return by UTC hour with NW s.e. (lag 24 within-hour series is ~iid; use 5)
        _, r1h = rets[a]["1h"]
        b1h = rets[a]["1h"][0]
        hod = {}
        for hh, g in r1h.groupby(r1h.index.hour):
            x = g.dropna().values
            hod[int(hh)] = dict(mean_bp=1e4 * x.mean(), se_bp=1e4 * nw_se_mean(x, 5), vol_bp=1e4 * x.std(),
                                rel_volume=float(b1h.quote_volume[g.index].mean() / b1h.quote_volume.mean()))
        out["hour_of_day"] = hod
        _, r1d = rets[a]["1d"]
        dow = {}
        for dd, g in r1d.groupby(r1d.index.dayofweek):
            x = g.dropna().values
            dow[int(dd)] = dict(mean_bp=1e4 * x.mean(), se_bp=1e4 * nw_se_mean(x, 2), vol_bp=1e4 * x.std())
        out["day_of_week"] = dow
        res["assets"][a] = out
        print(a, "H=", round(out["scaling_H_1m_to_1w"], 3), flush=True)

    # lead-lag at 1m between BTC and ETH: corr(btc_{t-k}, eth_t)
    rb = rets["BTCUSDT"]["1m"][1]
    re_ = rets["ETHUSDT"]["1m"][1]
    j = pd.concat([rb, re_], axis=1, keys=["b", "e"]).dropna()
    ll = {}
    for k in range(-5, 6):
        ll[k] = float(j.b.shift(k).corr(j.e))
    res["leadlag_btc_eth_1m"] = ll
    ll_y = {}
    for y, g in j.groupby(j.index.year):
        ll_y[int(y)] = {"btc_leads_1": float(g.b.shift(1).corr(g.e)), "eth_leads_1": float(g.e.shift(1).corr(g.b)),
                        "contemp": float(g.b.corr(g.e))}
    res["leadlag_by_year"] = ll_y

    (ROOT / "research/experiments/E001_results.json").write_text(json.dumps(res, indent=1, default=float))
    figures(res, rets)


def figures(res, rets):
    # 1. tails: survival function of standardized 1m/1h/1d returns vs Gaussian
    fig, axs = plt.subplots(1, 3, figsize=(11, 3.4), sharey=True)
    for ax, h in zip(axs, ["1m", "1h", "1d"]):
        for a in ASSETS:
            x = rets[a][h][1].dropna().values
            z = np.sort(np.abs((x - x.mean()) / x.std()))
            sf = 1 - np.arange(len(z)) / len(z)
            ax.loglog(z, sf, color=ASSET_COLOR[a], label=a)
        g = np.logspace(-1, 1.3, 100)
        ax.loglog(g, 2 * stats.norm.sf(g), color=INK2, ls="--", lw=1, label="Gaussian")
        ax.set_xlim(0.3, 40)
        ax.set_ylim(1e-6, 1.2)
        ax.set_title(f"P(|z|>x), {h} returns")
        ax.set_xlabel("|standardized return|")
    axs[0].legend()
    fig.savefig(FIG / "E001_tails.png")
    plt.close(fig)

    # 2. ACF of returns and absolute returns, 1m and 1h
    fig, axs = plt.subplots(1, 3, figsize=(11, 3.4))
    for a in ASSETS:
        x = rets[a]["1m"][1].dropna().values
        axs[0].plot(range(1, 11), acf(x, 10)[1:], marker="o", ms=4, color=ASSET_COLOR[a], label=a)
        x = rets[a]["1h"][1].dropna().values
        axs[1].plot(range(1, 25), acf(x, 24)[1:], marker="o", ms=3, color=ASSET_COLOR[a])
        x5 = np.abs(rets[a]["5m"][1].dropna().values)
        lags = np.unique(np.logspace(0, np.log10(288 * 20), 40).astype(int))
        ac = acf(x5, lags.max())
        axs[2].loglog(lags * 5 / 60, np.clip(ac[lags], 1e-3, None), color=ASSET_COLOR[a])
    for ax, n in ((axs[0], len(rets["BTCUSDT"]["1m"][1].dropna())), (axs[1], len(rets["BTCUSDT"]["1h"][1].dropna()))):
        ax.axhspan(-2 / np.sqrt(n), 2 / np.sqrt(n), color="#e4e3df", alpha=0.8, lw=0)
        ax.axhline(0, color=INK2, lw=0.8)
    axs[0].set_title("ACF of 1m returns")
    axs[0].set_xlabel("lag (minutes)")
    axs[1].set_title("ACF of 1h returns")
    axs[1].set_xlabel("lag (hours)")
    axs[2].set_title("ACF of |5m returns| (log-log)")
    axs[2].set_xlabel("lag (hours)")
    axs[0].legend()
    fig.savefig(FIG / "E001_acf.png")
    plt.close(fig)

    # 3. hour-of-day seasonality (BTC, ETH)
    fig, axs = plt.subplots(1, 3, figsize=(11, 3.4))
    for a in ASSETS:
        hod = res["assets"][a]["hour_of_day"]
        hrs = sorted(hod)
        m = np.array([hod[h]["mean_bp"] for h in hrs])
        se = np.array([hod[h]["se_bp"] for h in hrs])
        axs[0].errorbar(np.array(hrs) + 0.15 * ASSETS.index(a), m, yerr=1.96 * se, fmt="o", ms=3, color=ASSET_COLOR[a], label=a, lw=1)
        axs[1].plot(hrs, [hod[h]["vol_bp"] for h in hrs], color=ASSET_COLOR[a])
        axs[2].plot(hrs, [hod[h]["rel_volume"] for h in hrs], color=ASSET_COLOR[a])
    axs[0].axhline(0, color=INK2, lw=0.8)
    axs[0].set_title("mean 1h return by UTC hour (bp, 95% CI)")
    axs[1].set_title("1h return std by UTC hour (bp)")
    axs[2].set_title("relative quote volume by UTC hour")
    for ax in axs:
        ax.set_xlabel("UTC hour")
    axs[0].legend(fontsize=7)
    fig.savefig(FIG / "E001_seasonality.png")
    plt.close(fig)


if __name__ == "__main__":
    main()
