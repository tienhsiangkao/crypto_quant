"""E028 — H014: permanent vs temporary impact by aggressive-trade size (aggTrades features).

Per UTC day and asset: r_t = 1-minute log return of the last trade price; flows q_small (< $10k),
q_mid ($10k-100k), q_large (>= $100k) = aggressor-signed USD notional per minute, each divided by its
own std over the previous 1440 minutes. OLS within day: r_t = a + sum_bucket sum_{k=0..30} b_{bucket,k} q_{bucket,t-k}.
tau_bucket = 1 - B30_bucket / b0_bucket (requires b0 > 0). Statistic: mean_day(tau_large - tau_small).
Exclusion (amendment of H014 before analysis): days with < 50 minutes containing large-trade flow.
Partition: discovery 2018..2022 | validation 2023..2024 (aggTrades features under data/processed).
Reproduce: python -m research.experiments.E028_size_bucket_impact discovery
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "data/processed/aggtrades"
K = 30
BUCKETS = ("q_small", "q_mid", "q_large")


def load_features(sym, y0, y1):
    files = sorted(p for p in (SRC / sym).glob(f"{sym}-*.parquet") if y0 <= int(p.stem.split("-")[1]) <= y1)
    df = pd.concat([pd.read_parquet(p) for p in files]).set_index("time").sort_index()
    full = pd.date_range(df.index[0], df.index[-1], freq="1min")
    df = df.reindex(full)
    df[list(BUCKETS)] = df[list(BUCKETS)].fillna(0.0)
    df["last"] = df["last"].ffill()
    return df, len(files)


def run(partition="discovery"):
    y0, y1 = (2018, 2022) if partition == "discovery" else (2023, 2024)
    res = {"partition": partition}
    alld = []
    for sym in ("BTCUSDT", "ETHUSDT"):
        df, nfiles = load_features(sym, y0 - (1 if partition == "validation" else 0), y1)
        r = np.log(df["last"]).diff()
        Q = {b: df[b] / df[b].rolling(1440, min_periods=720).std().shift(1) for b in BUCKETS}
        lag = np.column_stack([Q[b].shift(k).values for b in BUCKETS for k in range(K + 1)])
        rv = r.groupby(r.index.floor("1D")).std()
        rows = []
        for d, idx in r.groupby(r.index.floor("1D")).indices.items():
            if d.year < y0:
                continue
            if (df["q_large"].values[idx] != 0).sum() < 50:
                continue
            y, X = r.values[idx], lag[idx]
            m = np.isfinite(y) & np.isfinite(X).all(axis=1)
            if m.sum() < 1000:
                continue
            b = np.linalg.lstsq(np.column_stack([np.ones(m.sum()), X[m]]), y[m], rcond=None)[0][1:]
            row = dict(day=d, rv=rv.loc[d])
            for j, bk in enumerate(BUCKETS):
                bb = b[j * (K + 1):(j + 1) * (K + 1)]
                row[f"b0_{bk}"], row[f"B30_{bk}"] = bb[0], bb.sum()
                row[f"tau_{bk}"] = 1 - bb.sum() / bb[0] if bb[0] > 0 else np.nan
            rows.append(row)
        D = pd.DataFrame(rows).set_index("day")
        D["rv_med90"] = D.rv.rolling(90, min_periods=30).median().shift(1)
        D["high"] = D.rv > D.rv_med90
        D["gap"] = D.tau_q_large - D.tau_q_small
        D["asset"] = sym
        alld.append(D)
        g = D.gap.dropna()
        res[sym] = dict(n_days=len(D), months_of_data=nfiles,
                        tau_small=round(float(D.tau_q_small.mean()), 4), tau_mid=round(float(D.tau_q_mid.mean()), 4),
                        tau_large=round(float(D.tau_q_large.mean()), 4),
                        b0_small=float(D.b0_q_small.median()), b0_large=float(D.b0_q_large.median()),
                        gap_mean=round(float(g.mean()), 4), gap_t=round(float(g.mean() / (g.std() / np.sqrt(len(g)))), 2),
                        gap_median=round(float(g.median()), 4),
                        gap_high=round(float(D[D.high].gap.mean()), 4), gap_low=round(float(D[~D.high].gap.mean()), 4),
                        by_year={int(yy): round(float(gg.gap.mean()), 4) for yy, gg in D.groupby(D.index.year)})
        print(sym, json.dumps(res[sym], default=float), flush=True)
    D = pd.concat(alld)
    g = D.gap.dropna()
    res["pooled"] = dict(gap_mean=round(float(g.mean()), 4), gap_t=round(float(g.mean() / (g.std() / np.sqrt(len(g)))), 2),
                         gap_median=round(float(g.median()), 4), n=len(g),
                         gap_high=round(float(D[D.high].gap.mean()), 4), gap_low=round(float(D[~D.high].gap.mean()), 4))
    print("POOLED", json.dumps(res["pooled"]), flush=True)
    D.to_csv(ROOT / f"research/experiments/E028_{partition}_days.csv")
    (ROOT / f"research/experiments/E028_{partition}_results.json").write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
