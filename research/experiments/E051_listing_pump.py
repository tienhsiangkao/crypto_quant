"""E051 — H038: listing-day pump predicts the post-listing drift (spec: REGISTRY H038).

Reproduce: python -m research.experiments.E051_listing_pump discovery|validation
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

import src  # noqa: F401
from src.data.store import PROC

ROOT = Path(__file__).resolve().parents[2]


def run(partition="discovery"):
    assert partition in ("discovery", "validation")
    ev = pd.read_csv(ROOT / f"research/experiments/E044_{partition}_events.csv", parse_dates=["d0"])
    if partition == "discovery":
        ev = ev[ev.d0 >= pd.Timestamp("2019-01-01", tz="UTC")]
    pumps = []
    for r in ev.itertuples():
        k = pd.read_parquet(PROC / f"spot_{r.ticker}_1h.parquet", columns=["open", "close"])
        c = k.close.copy()
        c.index = c.index + pd.Timedelta(hours=1)
        a = r.d0 + pd.Timedelta(days=2)
        p0, pa = float(k.open.iloc[0]), c.get(a, np.nan)
        pumps.append(np.log(pa / p0) if p0 > 0 and np.isfinite(pa) else np.nan)
    ev["pump"] = pumps
    D = ev.dropna(subset=["pump", "car"]).copy()
    D["x"] = D.pump.rank(pct=True) - 0.5
    res = {"partition": partition, "n": len(D), "median_pump_pct": round(float(np.expm1(D.pump.median()) * 100), 1)}
    for col in ("car", "simple_ex") if "simple_ex" in D else ("car",):
        m = sm.OLS(D[col].values, sm.add_constant(D.x.values)).fit(cov_type="cluster", cov_kwds={"groups": pd.factorize(D.month)[0]})
        res[f"slope_{col}"] = dict(slope_pct=round(float(m.params[1] * 100), 2), t=round(float(m.tvalues[1]), 2))
    q = D.pump.rank(pct=True)
    res["tercile_car_pct"] = {nm: round(float(D.car[s].mean() * 100), 2) for nm, s in
                              (("low_pump", q <= 1 / 3), ("mid", (q > 1 / 3) & (q <= 2 / 3)), ("high_pump", q > 2 / 3))}
    if "perp" in D and D.perp.sum() >= 15:
        P = D[D.perp]
        m = sm.OLS(P.car.values, sm.add_constant((P.pump.rank(pct=True) - 0.5).values)).fit(cov_type="HC1")
        res["with_perp"] = dict(n=len(P), slope_pct=round(float(m.params[1] * 100), 2), t=round(float(m.tvalues[1]), 2))
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E051_{partition}_results.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
