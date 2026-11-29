"""E029 — H015: does the future return scale with the volatility shock (vol feedback)?
Reproduce: python -m research.experiments.E029_vol_feedback discovery
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

from src.data.store import DISCOVERY_END, HOLDOUT_START, load
from src.signals.hourly import fwd_sum, highvol_flag, hourly_returns, sigma

ROOT = Path(__file__).resolve().parents[2]


def frame(a, lo, hi, start):
    df = load("spot", a, "1m")
    df = df[(df.index >= lo) & (df.index < hi)]
    r1 = np.log(df.close).diff()
    rv = (r1 ** 2).resample("1h").sum(min_count=50)
    r = hourly_returns(df)
    sig = sigma(r.values)
    s_prev = np.roll(sig, 1)
    f = pd.DataFrame({"u": np.clip(r.values / s_prev, -6, 6),
                      "v": np.log(np.sqrt(rv.reindex(r.index).values)) - np.log(s_prev),
                      "hv": highvol_flag(sig).astype(float),
                      "y4": fwd_sum(r.values, 4) / (sig * 2)}, index=r.index)
    f = f.replace([np.inf, -np.inf], np.nan).dropna()
    f["v"] = f.v.clip(-3, 3)
    f["asset"] = a
    return f[f.index >= start]


def fit(d):
    X = sm.add_constant(pd.DataFrame({"u": d.u, "v": d.v, "u_hv": d.u * d.hv}))
    o = sm.OLS(d.y4, X).fit(cov_type="HAC", cov_kwds={"maxlags": 12})
    return dict(b_v=round(float(o.params["v"]), 4), t_v=round(float(o.tvalues["v"]), 2),
                b_u=round(float(o.params["u"]), 4), t_u=round(float(o.tvalues["u"]), 2),
                b_uhv=round(float(o.params["u_hv"]), 4), t_uhv=round(float(o.tvalues["u_hv"]), 2), n=int(o.nobs))


def run(partition="discovery"):
    lo, hi, start = {"discovery": (pd.Timestamp("2017-10-01", tz="UTC"), DISCOVERY_END, pd.Timestamp("2018-01-01", tz="UTC")),
                     "validation": (DISCOVERY_END - pd.Timedelta(days=100), HOLDOUT_START, DISCOVERY_END)}[partition]
    F = pd.concat([frame(a, lo, hi, start) for a in ("BTCUSDT", "ETHUSDT")])
    res = {"partition": partition, "pooled": fit(F), "up": fit(F[F.u > 0]), "down": fit(F[F.u < 0])}
    for a, g in F.groupby("asset"):
        res[a] = fit(g)
    # descriptive: mean y4 by vol-shock quintile within up and down moves (|u| > 1)
    big = F[F.u.abs() > 1].copy()
    big["vq"] = pd.qcut(big.v, 5, labels=False)
    res["y4_by_vshock_quintile"] = {s: big[np.sign(big.u) == (1 if s == "up" else -1)].groupby("vq").y4.mean().round(4).tolist() for s in ("up", "down")}
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E029_{partition}_results.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
