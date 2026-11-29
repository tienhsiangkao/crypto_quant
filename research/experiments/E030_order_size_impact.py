"""E030 — H014b: persistence of price impact for reconstructed taker orders, large vs small.

Per asset-month (data/processed/orders): r_t 1-minute log return of last trade price; Q_bucket signed
order notional ($M) per minute for small (< $10k), mid, large (>= $100k) orders. Pooled monthly OLS:
r_t = a + sum_bucket sum_{k=0..30} b_{bucket,k} Q_{bucket,t-k}. b0, B30 per bucket; pi = B30 / b0.
Registered statistic: mean over asset-months of (pi_large - pi_small), NW t (lag 2).
Exclusion: asset-months with b0 <= 0 for small or large; > 20% excluded -> ill-posed (INCONCLUSIVE).
Descriptive: impact per $1M by bucket; pi on high- vs low-vol days (day RV vs trailing-90-day median,
computed within the available months).
Partition: discovery (ETH 2018-22, BTC 2018-20) | validation (BTC, ETH 2023-24).
Reproduce: python -m research.experiments.E030_order_size_impact discovery
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from src.statistics.core import nw_se_mean

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "data/processed/orders"
K = 30
B = ("Q_small", "Q_mid", "Q_large")
SETS = {"discovery": [("ETHUSDT", 2018, 2022), ("BTCUSDT", 2018, 2020)],
        "validation": [("ETHUSDT", 2023, 2024), ("BTCUSDT", 2023, 2024)]}


def fit(r, Q, mask=None):
    X = np.column_stack([Q[b].shift(k).values for b in B for k in range(K + 1)])
    m = np.isfinite(r.values) & np.isfinite(X).all(axis=1)
    if mask is not None:
        m &= mask
    if m.sum() < 2000:
        return None
    coef = np.linalg.lstsq(np.column_stack([np.ones(m.sum()), X[m]]), r.values[m], rcond=None)[0][1:]
    out = {}
    for i, b in enumerate(B):
        c = coef[i * (K + 1):(i + 1) * (K + 1)]
        out[b] = (c[0], c.sum())
    return out


def run(partition="discovery"):
    rows = []
    for sym, y0, y1 in SETS[partition]:
        files = sorted(p for p in (SRC / sym).glob(f"{sym}-*.parquet") if y0 <= int(p.stem.split("-")[1]) <= y1)
        rv_hist = []
        for f in files:
            df = pd.read_parquet(f).set_index("time").sort_index()
            full = pd.date_range(df.index[0].floor("D"), df.index[-1].ceil("D") - pd.Timedelta(minutes=1), freq="1min")
            df = df.reindex(full)
            Q = {b: df[b].fillna(0.0) for b in B}
            r = np.log(df["last"].ffill()).diff()
            res = fit(r, Q)
            if res is None:
                continue
            day = r.index.floor("D")
            rv = r.groupby(day).std()
            med = pd.Series(rv_hist[-90:]).median() if len(rv_hist) >= 30 else rv.median()
            rv_hist.extend(rv.tolist())
            hi_days = rv.index[rv > med]
            hi_mask = np.asarray(day.isin(hi_days))
            res_hi, res_lo = fit(r, Q, hi_mask), fit(r, Q, ~hi_mask)
            row = dict(sym=sym, month=f.stem.split("-", 1)[1])
            for b in B:
                b0, B30 = res[b]
                row[f"b0_{b}"], row[f"B30_{b}"] = b0, B30
                row[f"pi_{b}"] = B30 / b0 if b0 > 0 else np.nan
                for tag, rr in (("hi", res_hi), ("lo", res_lo)):
                    row[f"pi_{b}_{tag}"] = (rr[b][1] / rr[b][0]) if rr and rr[b][0] > 0 else np.nan
            rows.append(row)
            print(sym, row["month"], {b: (round(row[f"b0_{b}"] * 1e4, 2), round(row[f"pi_{b}"], 3) if np.isfinite(row[f"pi_{b}"]) else None) for b in B}, flush=True)
    D = pd.DataFrame(rows).sort_values(["month", "sym"])
    D.to_csv(ROOT / f"research/experiments/E030_{partition}_months.csv", index=False)
    excl = D.pi_Q_small.isna() | D.pi_Q_large.isna()
    gap = (D.pi_Q_large - D.pi_Q_small)[~excl]
    res = {"partition": partition, "n_asset_months": len(D), "excluded_frac": round(float(excl.mean()), 3),
           "ill_posed": bool(excl.mean() > 0.20),
           "gap_mean": round(float(gap.mean()), 4), "gap_t": round(float(gap.mean() / nw_se_mean(gap.values, 2)), 2),
           "gap_median": round(float(gap.median()), 4), "frac_months_gap_pos": round(float((gap > 0).mean()), 3),
           "pi_mean": {b: round(float(D[f"pi_{b}"].mean()), 3) for b in B},
           "impact_bp_per_$1M_b0": {b: round(float(D[f"b0_{b}"].median() * 1e4), 3) for b in B},
           "impact_bp_per_$1M_B30": {b: round(float(D[f"B30_{b}"].median() * 1e4), 3) for b in B},
           "gap_hi_vol": round(float((D.pi_Q_large_hi - D.pi_Q_small_hi).mean()), 4),
           "gap_lo_vol": round(float((D.pi_Q_large_lo - D.pi_Q_small_lo).mean()), 4),
           "by_sym": {s: dict(gap=round(float((g.pi_Q_large - g.pi_Q_small).mean()), 4), n=len(g)) for s, g in D.groupby("sym")}}
    print(json.dumps(res, indent=1), flush=True)
    (ROOT / f"research/experiments/E030_{partition}_results.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
