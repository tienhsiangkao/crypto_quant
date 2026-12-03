"""E127 — H114: do Launchpool listings fade more than other new listings? (spec: REGISTRY H114; H030/E044 events).

Reproduce: python -m research.experiments.E127_launchpool discovery|validation
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[2]
GATE = {"discovery": -2.0, "validation": -1.65}


def run(partition="discovery"):
    lp = set((ROOT / "data/raw/binance/binance_launchpool_tickers.txt").read_text(encoding="utf-8").strip().split(","))
    E = pd.read_csv(ROOT / f"research/experiments/E044_{partition}_events.csv")
    E["d0"] = pd.to_datetime(E.d0, utc=True)
    if partition == "discovery":
        E = E[E.d0 >= pd.Timestamp("2020-09-01", tz="UTC")]
    E["lp"] = E.ticker.str[:-4].isin(lp)
    A, B = E[E.lp], E[~E.lp]
    res = {"partition": partition, "launchpool": int(len(A)), "other": int(len(B)), "launchpool_coins": sorted(A.ticker.str[:-4])}
    for col in ("car", "car_2_32", "car_32_92", "short_net"):
        a, b = A[col].dropna(), B[col].dropna()
        t = stats.ttest_ind(a, b, equal_var=False)
        res[col] = dict(lp_mean_pct=round(float(a.mean() * 100), 2), other_mean_pct=round(float(b.mean() * 100), 2),
                        diff_pct=round(float((a.mean() - b.mean()) * 100), 2), welch_t=round(float(t.statistic), 2),
                        lp_median_pct=round(float(a.median() * 100), 2), other_median_pct=round(float(b.median() * 100), 2))
    p = res["car"]
    res["pass"] = bool(len(A) >= 8 and p["diff_pct"] < 0 and p["welch_t"] <= GATE[partition])
    if len(A) < 8:
        res["verdict"] = "inconclusive (< 8 Launchpool events)"
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E127_{partition}_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
