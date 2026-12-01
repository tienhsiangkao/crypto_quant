"""E085 — H067: high perp funding (leverage) erodes the forward variance premium (spec: REGISTRY H067). Validation only.

Reproduce: python -m research.experiments.E085_leverage_vrp
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

import src  # noqa: F401
from research.experiments.E034_dormancy import regime
from src.data.store import PROC
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
LO, HI = pd.Timestamp("2023-07-01", tz="UTC"), pd.Timestamp("2024-12-01", tz="UTC")


def vrp_frame(asset):
    bv = pd.read_parquet(PROC / f"option_{asset}BVOL_daily.parquet").bvol
    k = pd.read_parquet(PROC / f"spot_{asset}USDT_1h.parquet", columns=["close"]).close
    k.index = k.index + pd.Timedelta(hours=1)
    p = k[k.index.hour == 0]
    p = p[~p.index.duplicated()].asfreq("1D")
    r = np.log(p).diff()
    bv.index = bv.index.floor("1D")
    bv = bv[~bv.index.duplicated(keep="last")].reindex(r.index)
    fwd = 365 * (r ** 2)[::-1].rolling(30, min_periods=28).mean()[::-1].shift(-1)
    fr = pd.read_parquet(PROC / f"um_{asset}USDT_funding.parquet").funding_rate
    fr.index = fr.index.floor("h")
    fd = fr.groupby(fr.index.ceil("1D")).sum().asfreq("1D", fill_value=0.0)
    F = fd.rolling(7, min_periods=7).sum() * 365 / 7
    D = pd.DataFrame({"vrp": (bv / 100) ** 2 - fwd, "F": F.reindex(r.index), "bvol": bv})
    return D


def run():
    lev = regime()
    res = {}
    ts, sl = [], []
    for a in ("BTC", "ETH"):
        D = vrp_frame(a)
        D["lev"] = lev.reindex(D.index)
        D = D.loc[LO:HI - pd.Timedelta(days=1)].dropna(subset=["vrp", "F"])
        m = sm.OLS(D.vrp, sm.add_constant(D.F)).fit(cov_type="HAC", cov_kwds={"maxlags": 30})
        w = D.dropna(subset=["lev"])
        m2 = sm.OLS(w.vrp, sm.add_constant(w.lev)).fit(cov_type="HAC", cov_kwds={"maxlags": 30})
        terc = pd.qcut(D.F, 3, labels=["low", "mid", "high"])
        med = D.F.rolling(90, min_periods=60).median().shift(1)
        M = D[D.index.day == 1].copy()
        M["ok"] = (M.F < med.reindex(M.index))
        always = M.vrp
        filt = M.vrp.where(M.ok, 0.0)
        res[a] = dict(days=len(D), mean_F_pct=round(float(D.F.mean() * 100), 1),
                      slope_F=dict(coef=round(float(m.params["F"]), 3), t=round(float(m.tvalues["F"]), 2), r2=round(float(m.rsquared), 3)),
                      slope_market_lev=dict(coef=round(float(m2.params["lev"]), 3), t=round(float(m2.tvalues["lev"]), 2)),
                      vrp_by_F_tercile={k: round(float(v), 4) for k, v in D.vrp.groupby(terc, observed=True).mean().items()},
                      month_rule=dict(n=len(M), months_on=int(M.ok.sum()),
                                      always=dict(mean=round(float(always.mean()), 4), sharpe=round(float(always.mean() / always.std(ddof=1) * np.sqrt(12)), 2), worst=round(float(always.min()), 4)),
                                      filtered=dict(mean=round(float(filt.mean()), 4), sharpe=round(float(filt.mean() / filt.std(ddof=1) * np.sqrt(12)), 2), worst=round(float(filt.min()), 4))))
        sl.append(float(m.params["F"]))
        ts.append(float(m.tvalues["F"]))
    res["verdict_inputs"] = dict(both_negative=all(x < 0 for x in sl), mean_t=round(float(np.mean(ts)), 2))
    print(json.dumps(res, indent=1))
    (ROOT / "research/experiments/E085_validation_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    run()
