"""E005 — Sign-flip null calibration of candidate statistics H001-H003 on DISCOVERY (2018-2022).

Signs are drawn once per timestamp and shared across assets, preserving contemporaneous
cross-asset dependence for the pooled (asset-averaged) statistic.
Reproduce: python -m research.experiments.E005_null_calibration [partition]
partition = discovery (default) | validation   (validation is run ONLY via the registry procedure)
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from src.data.store import DISCOVERY_END, HOLDOUT_START, load, load_through_holdout
from src.signals.hourly import STATS, highvol_flag, hourly_returns, sigma

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ["BTCUSDT", "ETHUSDT", "ETHBTC"]
DIRECTION = {"H001": -1, "H002": +1, "H003": +1}


def frame(partition):
    rs = {}
    for a in ASSETS:
        df = load("spot", a, "1m")
        # include 90 days of warm-up before the partition start for sigma / vol-regime
        if partition == "discovery":
            df = df[(df.index >= "2017-10-01") & (df.index < DISCOVERY_END)]
        elif partition == "validation":
            df = df[df.index >= DISCOVERY_END - pd.Timedelta(days=95)]
        else:  # holdout: single registered final test
            df = load_through_holdout("spot", a, "1m", "H001-H003 final holdout test (registry)")
            df = df[df.index >= HOLDOUT_START - pd.Timedelta(days=95)]
        rs[a] = hourly_returns(df)
    R = pd.DataFrame(rs).fillna(0.0)
    start = {"discovery": pd.Timestamp("2018-01-01", tz="UTC"), "validation": DISCOVERY_END, "holdout": HOLDOUT_START}[partition]
    return R, start


def run(partition="discovery", n_null=400, seed=7):
    R, start = frame(partition)
    keep = (R.index >= start)
    out = {"partition": partition, "start": str(start), "end": str(R.index[-1]), "n_hours": int(keep.sum()), "tests": {}}
    sig = {a: sigma(R[a].values) for a in ASSETS}
    hv = {a: highvol_flag(sig[a]) for a in ASSETS}
    rng = np.random.default_rng(seed)
    signs = rng.choice([-1.0, 1.0], size=(n_null, len(R)))
    for h, fn in STATS.items():
        kw = lambda a: ({"hv": hv[a][keep]} if h == "H003" else {})  # noqa: E731
        obs = {a: fn(R[a].values[keep], sig[a][keep], **kw(a)) for a in ASSETS}
        null = np.zeros((n_null, len(ASSETS)))
        for i in range(n_null):
            for j, a in enumerate(ASSETS):
                rr = np.abs(R[a].values) * signs[i]
                null[i, j] = fn(rr[keep], sig[a][keep], **kw(a))
        d = DIRECTION[h]
        pooled = np.mean(list(obs.values()))
        pn = null.mean(axis=1)
        res = {"observed": obs, "pooled": pooled,
               "null_sd": dict(zip(ASSETS, null.std(axis=0).tolist())), "pooled_null_sd": float(pn.std()),
               "p_one_sided": {a: float((1 + np.sum(d * null[:, j] >= d * obs[a])) / (n_null + 1)) for j, a in enumerate(ASSETS)},
               "p_pooled": float((1 + np.sum(d * pn >= d * pooled)) / (n_null + 1)),
               "z_pooled": float(d * (pooled - pn.mean()) / pn.std())}
        out["tests"][h] = res
        print(h, json.dumps({k: (round(v, 4) if isinstance(v, float) else {a: round(x, 4) for a, x in v.items()}) for k, v in res.items()}), flush=True)
    # by-year values (descriptive only)
    if partition == "discovery":
        by = {}
        for y in range(2018, 2023):
            m = keep & (R.index.year == y)
            by[y] = {h: {a: round(fn(R[a].values[m], sig[a][m], **({"hv": hv[a][m]} if h == "H003" else {})), 4) for a in ASSETS} for h, fn in STATS.items()}
        out["by_year"] = by
        print(json.dumps(by))
    (ROOT / f"research/experiments/E005_{partition}_results.json").write_text(json.dumps(out, indent=1, default=float))
    return out


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
