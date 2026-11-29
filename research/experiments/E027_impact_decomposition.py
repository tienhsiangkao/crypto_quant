"""E027 — H013: permanent vs temporary price impact of aggressor-signed flow, by volatility regime.

Per UTC day and asset (Binance spot 1m klines):
  q_t = (2*taker_buy_base - volume)_t / std of q over the previous 1440 minutes (ex-ante)
  r_t = 1-minute log return (close-to-close)
  OLS within the day: r_t = a + sum_{k=0..30} b_k q_{t-k}
  b0 = immediate impact, B30 = sum b_k, tau = 1 - B30/b0 (share of immediate impact reversed in 30 min)
Regime: day RV (std of 1m returns) > trailing-90-day median of daily RV (days before the day).
Registered statistic: mean tau(high) - mean tau(low), Welch t on day-level tau, pooled BTC+ETH.
Robustness: medians, tau trimmed to [-2, 3], pooled-regression tau per regime, by year,
monthly block bootstrap of the difference.
Partition: discovery 2018-01..2022-12 | validation 2023-01..2024-12.
Reproduce: python -m research.experiments.E027_impact_decomposition discovery
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from src.data.store import DISCOVERY_END, HOLDOUT_START, load

ROOT = Path(__file__).resolve().parents[2]
K = 30


def day_stats(df):
    r = np.log(df.close).diff()
    q_raw = 2 * df.taker_buy_base - df.volume
    q = q_raw / q_raw.rolling(1440, min_periods=720).std().shift(1)
    out = []
    lagged = np.column_stack([q.shift(k).values for k in range(K + 1)])
    rv_all = r.groupby(r.index.floor("1D")).std()
    for d, idx in r.groupby(r.index.floor("1D")).indices.items():
        y = r.values[idx]
        X = lagged[idx]
        m = np.isfinite(y) & np.isfinite(X).all(axis=1)
        if m.sum() < 1000:
            continue
        Xm = np.column_stack([np.ones(m.sum()), X[m]])
        b = np.linalg.lstsq(Xm, y[m], rcond=None)[0][1:]
        b0, B = b[0], b.sum()
        out.append(dict(day=d, b0=b0, B30=B, tau=1 - B / b0 if b0 > 0 else np.nan, rv=rv_all.loc[d], n=int(m.sum())))
    D = pd.DataFrame(out).set_index("day")
    D["rv_med90"] = D.rv.rolling(90, min_periods=30).median().shift(1)
    D["high"] = D.rv > D.rv_med90
    return D.dropna(subset=["rv_med90"]), lagged, r


def welch(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    a, b = a[np.isfinite(a)], b[np.isfinite(b)]
    d = a.mean() - b.mean()
    return float(d), float(d / np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b)))


def pooled_tau(lagged, r, days):
    idx = r.index.floor("1D").isin(days)
    y, X = r.values[idx], lagged[idx]
    m = np.isfinite(y) & np.isfinite(X).all(axis=1)
    b = np.linalg.lstsq(np.column_stack([np.ones(m.sum()), X[m]]), y[m], rcond=None)[0][1:]
    return float(1 - b.sum() / b[0]), float(b[0]), float(b.sum())


def run(partition="discovery"):
    lo, hi = {"discovery": (pd.Timestamp("2017-10-01", tz="UTC"), DISCOVERY_END),
              "validation": (DISCOVERY_END - pd.Timedelta(days=100), HOLDOUT_START)}[partition]
    start = pd.Timestamp("2018-01-01", tz="UTC") if partition == "discovery" else DISCOVERY_END
    res = {"partition": partition}
    allD = []
    for a in ("BTCUSDT", "ETHUSDT"):
        df = load("spot", a, "1m")
        df = df[(df.index >= lo) & (df.index < hi)]
        D, lagged, r = day_stats(df)
        D = D[D.index >= start]
        D["asset"] = a
        allD.append(D)
        hi_d, lo_d = D[D.high], D[~D.high]
        dt_, t_ = welch(hi_d.tau, lo_d.tau)
        res[a] = dict(n_high=len(hi_d), n_low=len(lo_d), tau_high=round(float(hi_d.tau.mean()), 4), tau_low=round(float(lo_d.tau.mean()), 4),
                      diff=round(dt_, 4), t=round(t_, 2),
                      median_high=round(float(hi_d.tau.median()), 4), median_low=round(float(lo_d.tau.median()), 4),
                      pooled_tau_high=[round(x, 6) for x in pooled_tau(lagged, r, hi_d.index)],
                      pooled_tau_low=[round(x, 6) for x in pooled_tau(lagged, r, lo_d.index)],
                      by_year={int(y): dict(diff=round(welch(g[g.high].tau, g[~g.high].tau)[0], 4), n=len(g))
                               for y, g in D.groupby(D.index.year)})
        print(a, json.dumps(res[a]), flush=True)
    D = pd.concat(allD)
    d, t = welch(D[D.high].tau, D[~D.high].tau)
    tr = D.tau.clip(-2, 3)
    dtr, ttr = welch(tr[D.high], tr[~D.high])
    rng = np.random.default_rng(13)
    months = D.index.to_period("M").astype(str)
    um = np.unique(months)
    boots = []
    groups = {m: D[months == m] for m in um}
    for _ in range(1000):
        B = pd.concat([groups[m] for m in rng.choice(um, len(um))])
        boots.append(B[B.high].tau.mean() - B[~B.high].tau.mean())
    res["pooled"] = dict(diff=round(d, 4), t=round(t, 2), trimmed_diff=round(dtr, 4), trimmed_t=round(ttr, 2),
                         boot_ci95=np.quantile(boots, [0.025, 0.975]).round(4).tolist(),
                         p_boot_le0=float((np.array(boots) <= 0).mean()),
                         same_sign_both=bool(np.sign(res["BTCUSDT"]["diff"]) == np.sign(res["ETHUSDT"]["diff"])))
    print("POOLED", json.dumps(res["pooled"]), flush=True)
    D.to_csv(ROOT / f"research/experiments/E027_{partition}_days.csv")
    (ROOT / f"research/experiments/E027_{partition}_results.json").write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
