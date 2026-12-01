"""E061 — H046: BTC variance risk premium (BVOL² − realized variance) predicts BTC returns (spec: REGISTRY H046).

Reproduce: python -m research.experiments.E061_btc_vrp validation|holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

import src  # noqa: F401
from src.data.store import HOLD, LOG, PROC

ROOT = Path(__file__).resolve().parents[2]
WIN = {"validation": ("2023-07-01", "2025-01-01"), "holdout": ("2025-01-01", "2026-11-01")}
COST = 5e-4


def run(partition="validation"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\toption_BTCBVOL_daily, spot_BTCUSDT_1h\tH046 final holdout test (registry)\n")
    bv = pd.read_parquet(PROC / "option_BTCBVOL_daily.parquet").bvol
    k = pd.read_parquet(PROC / "spot_BTCUSDT_1h.parquet", columns=["close"]).close
    if ho:
        bv = pd.concat([bv, pd.read_parquet(HOLD / "option_BTCBVOL_daily.parquet").bvol])
        k = pd.concat([k, pd.read_parquet(HOLD / "spot_BTCUSDT_1h.parquet", columns=["close"]).close])
    k.index = k.index + pd.Timedelta(hours=1)
    p = k[k.index.hour == 0]
    p = p[~p.index.duplicated()].asfreq("1D")
    r = np.log(p).diff()
    bv.index = bv.index.floor("1D")
    rv = 365 * (r ** 2).rolling(30, min_periods=25).mean()
    vrp = (bv.reindex(r.index) / 100) ** 2 - rv
    fwd7 = np.log(p).shift(-7) - np.log(p)
    fwd30 = np.log(p).shift(-30) - np.log(p)
    mondays = [d for d in r.index if d.weekday() == 0 and lo <= d < hi and d + pd.Timedelta(days=7) < hi]
    W = pd.DataFrame({"vrp": vrp, "bv2": (bv.reindex(r.index) / 100) ** 2, "rv": rv, "y": fwd7}).loc[mondays].dropna()
    res = {"partition": partition, "weeks": len(W), "mean_vrp": round(float(W.vrp.mean()), 4)}
    for c in ("vrp", "bv2", "rv"):
        m = sm.OLS(W.y, sm.add_constant(W[c])).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
        res[f"slope_{c}"] = dict(coef=round(float(m.params[c]), 4), t=round(float(m.tvalues[c]), 2), r2=round(float(m.rsquared), 3))
    Dd = pd.DataFrame({"vrp": vrp, "y": fwd30})
    Dd = Dd[(Dd.index >= lo) & (Dd.index + pd.Timedelta(days=30) < hi)].dropna()
    m = sm.OLS(Dd.y, sm.add_constant(Dd.vrp)).fit(cov_type="HAC", cov_kwds={"maxlags": 30})
    res["slope_vrp_30d_daily"] = dict(coef=round(float(m.params["vrp"]), 4), t=round(float(m.tvalues["vrp"]), 2))
    med = vrp.rolling(364, min_periods=150).median()
    on = (vrp > med).reindex(W.index).astype(float)
    pnl = on * W.y - COST * on.diff().abs().fillna(on.iloc[0])
    res["timing_book"] = dict(weeks_on=int(on.sum()), ann_pct=round(float(pnl.mean() * 52 * 100), 1), buyhold_ann_pct=round(float(W.y.mean() * 52 * 100), 1),
                              sharpe=round(float(pnl.mean() / pnl.std() * np.sqrt(52)), 2), buyhold_sharpe=round(float(W.y.mean() / W.y.std() * np.sqrt(52)), 2))
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E061_{partition}_results.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "validation")
