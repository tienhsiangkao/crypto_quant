"""E084 — H066: round-number crossings and stop-loss cascades (spec: REGISTRY H066).

Reproduce: python -m research.experiments.E084_round_numbers discovery|validation|holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

import src  # noqa: F401
from src.data.store import HOLD, LOG, PROC
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2018-01-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01"), "holdout": ("2025-01-01", "2026-11-01")}
STEP = {"BTCUSDT": (1000.0, 10000.0), "ETHUSDT": (100.0, 1000.0)}


def crosses(a, b, step):
    lo, hi = np.minimum(a, b), np.maximum(a, b)
    return np.floor(hi / step) > np.floor(lo / step) - (np.mod(lo, step) == 0)


def frame(sym, partition):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    k = pd.read_parquet(PROC / f"spot_{sym}_1h.parquet", columns=["high", "low", "close"])
    if partition == "holdout":
        k = pd.concat([k, pd.read_parquet(HOLD / f"spot_{sym}_1h.parquet", columns=["high", "low", "close"])])
    k = k[~k.index.duplicated()].asfreq("1h")
    c, h, l = k.close, k.high, k.low
    pc = c.shift(1)
    r = np.log(c / pc)
    step, major = STEP[sym]
    D = pd.DataFrame({"r": r, "r1": r.shift(-1), "r4": np.log(c.shift(-4) / c)})
    D["cross"] = crosses(pc.values, c.values, step)
    D["major"] = crosses(pc.values, c.values, major)
    up = c >= pc
    # touched a round level beyond the start in the move's direction intrabar, but the close did not cross
    touch_up = np.floor(h / step) > np.floor(pc / step)
    touch_dn = np.ceil(l / step) < np.ceil(pc / step)
    D["reject"] = (~D.cross) & np.where(up, touch_up, touch_dn)
    D["z1"] = np.sign(D.r) * D.r1 * 1e4
    D["z4"] = np.sign(D.r) * D.r4 * 1e4
    D["asset"] = sym
    D = D[(D.index >= lo) & (D.index < hi - pd.Timedelta(hours=4))].dropna(subset=["r", "r1", "r4"])
    D = D[D.r != 0]
    D["dec"] = D.groupby(D.index.year).r.transform(lambda x: pd.qcut(x.abs(), 10, labels=False, duplicates="drop"))
    D["cell"] = D.asset + "_" + D.index.year.astype(str) + "_" + D.dec.astype(str)
    return D


def coef(D, y, x):
    Xd = pd.get_dummies(D.cell, drop_first=False, dtype=float)
    X = pd.concat([D[[x]].astype(float), Xd], axis=1)
    m = sm.OLS(D[y].values, X.values).fit(cov_type="HAC", cov_kwds={"maxlags": 24})
    return dict(coef_bp=round(float(m.params[0]), 2), t=round(float(m.tvalues[0]), 2), n_events=int(D[x].sum()))


def run(partition="discovery"):
    if partition == "holdout":
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_BTCUSDT_1h, spot_ETHUSDT_1h\tH066 final holdout test (registry)\n")
    D = pd.concat([frame(s, partition) for s in STEP]).sort_index()
    res = {"partition": partition, "hours": len(D), "primary": coef(D, "z1", "cross"),
           "reject_z1": coef(D, "z1", "reject"), "cross_z4": coef(D, "z4", "cross"), "major_z1": coef(D, "z1", "major")}
    for s in STEP:
        res[f"cross_{s}"] = coef(D[D.asset == s], "z1", "cross")
    res["by_year"] = {str(y): coef(g, "z1", "cross") for y, g in D.groupby(D.index.year)}
    ev = D.loc[D.cross, "z1"] - 10.0
    fade = -D.loc[D.cross, "z4"] - 10.0
    res["fade_4h"] = dict(gross_bp=round(float(-D.loc[D.cross, "z4"].mean()), 2), net_bp=round(float(fade.mean()), 2), net_t=round(float(nw_tstat(fade.values, 5)), 2))
    res["economics"] = dict(events=int(len(ev)), mean_signed_next_bp=round(float(D.loc[D.cross, "z1"].mean()), 2),
                            net_bp=round(float(ev.mean()), 2), net_t=round(float(nw_tstat(ev.values, 5)), 2))
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E084_{partition}_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
