"""E003 — Anatomy of the lag-24h negative autocorrelation (exploratory, DISCOVERY only).

Questions:
 1. Is it sharp at exactly 24h (5-min resolution: lag 288 vs 276..300)?
 2. Does it recur at 48h, 72h, 168h (multi-day/weekly windows)?
 3. Is it concentrated in particular UTC hours?
 4. Is it linear in the size of the lagged move, or driven by large moves?
 5. Mechanism discrimination: 'window drop-out' (traders using rolling 24h windows) predicts the
    response is to the return *leaving* the window, so E[r_t | r_{t-24}] should be negative even
    controlling for r_{t-24..t-1} (the rest of the window). Daily-cycle hypotheses predict a
    dependence on clock hour.
Reproduce: python -m research.experiments.E003_lag24_anatomy
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

from src.data.store import load
from src.statistics.core import resample_ohlcv
from src.statistics.plotstyle import ASSET_COLOR, INK2, plt

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ["BTCUSDT", "ETHUSDT", "ETHBTC"]


def std_ret(df1m, rule, hl_bars):
    b = resample_ohlcv(df1m, rule)
    r = np.log(b.close).diff().where(b["cov"] >= 0.9)
    v = (r ** 2).ewm(halflife=hl_bars, min_periods=int(3 * hl_bars)).mean().shift(1)
    return (r / np.sqrt(v)).clip(-6, 6), r


def corr_lag(u, k):
    return float(u.corr(u.shift(k)))


def main():
    res = {}
    fig, axs = plt.subplots(1, 3, figsize=(12, 3.5))
    for a in ASSETS:
        df = load("spot", a, "1m", until="discovery")
        df = df[df.index >= "2018-01-01"]  # drop 2017 (illiquid, bounce-dominated)
        u5, _ = std_ret(df, "5min", 288 * 3)
        lags5 = np.arange(240, 337)
        c5 = [corr_lag(u5, k) for k in lags5]
        u1, r1 = std_ret(df, "1h", 72)
        lagsh = list(range(1, 25)) + [47, 48, 49, 71, 72, 73, 95, 96, 97, 167, 168, 169]
        ch = {k: corr_lag(u1, k) for k in lagsh}
        # by hour-of-day of the *target* hour
        d = pd.DataFrame({"y": u1, "x24": u1.shift(24)}).dropna()
        hod = d.groupby(d.index.hour).apply(lambda g: g.y.corr(g.x24)).to_dict()
        # magnitude buckets of lagged move
        d["bucket"] = pd.cut(d.x24, [-6, -2, -1, -0.5, 0, 0.5, 1, 2, 6])
        mag = d.groupby("bucket", observed=True).y.agg(["mean", "count", "sem"]).reset_index()
        # regression: y_t on u_{t-24} controlling for sum of u_{t-23..t-1} and u_{t-1}, u_{t-25}
        X = pd.DataFrame({"u24": u1.shift(24), "u23": u1.shift(23), "u25": u1.shift(25),
                          "win": u1.shift(1).rolling(23).sum(), "u1": u1.shift(1), "u2": u1.shift(2)})
        dd = pd.concat([u1.rename("y"), X], axis=1).dropna()
        ols = sm.OLS(dd.y, sm.add_constant(dd.drop(columns="y"))).fit(cov_type="HAC", cov_kwds={"maxlags": 48})
        res[a] = dict(c5={int(k): v for k, v in zip(lags5, c5)}, c1h=ch, hod={int(k): float(v) for k, v in hod.items()},
                      magnitude=[dict(bucket=str(r.bucket), mean=float(r["mean"]), n=int(r["count"]), sem=float(r["sem"])) for _, r in mag.iterrows()],
                      ols_coef=ols.params.round(4).to_dict(), ols_t=ols.tvalues.round(2).to_dict(), n=int(ols.nobs))
        axs[0].plot(lags5 * 5 / 60, c5, color=ASSET_COLOR[a], label=a, lw=1.2)
        axs[1].plot(list(hod.keys()), list(hod.values()), marker="o", ms=3, color=ASSET_COLOR[a])
        axs[2].errorbar(np.arange(len(mag)) + 0.1 * ASSETS.index(a), mag["mean"], yerr=1.96 * mag["sem"], fmt="o-", ms=3, color=ASSET_COLOR[a], lw=1)
        print(a, "c288", round(c5[list(lags5).index(288)], 4), "OLS t", res[a]["ols_t"], flush=True)
    axs[0].axhline(0, color=INK2, lw=0.8)
    axs[0].set_title("corr(u5m_t, u5m_t-k) around k = 24h")
    axs[0].set_xlabel("lag (hours)")
    axs[0].legend(fontsize=7)
    axs[1].axhline(0, color=INK2, lw=0.8)
    axs[1].set_title("lag-24h corr by target UTC hour (1h)")
    axs[1].set_xlabel("UTC hour")
    axs[2].axhline(0, color=INK2, lw=0.8)
    axs[2].set_xticks(range(len(mag)))
    axs[2].set_xticklabels([str(b) for b in mag.bucket], rotation=45, fontsize=7)
    axs[2].set_title("E[u_t | u_t-24 bucket] (std units)")
    fig.tight_layout()
    fig.savefig(ROOT / "figures/E003_lag24_anatomy.png")
    (ROOT / "research/experiments/E003_results.json").write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
