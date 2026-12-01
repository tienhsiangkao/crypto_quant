"""E043 — H029: volatility-managed crypto exposure (spec: REGISTRY H029).

Reproduce: python -m research.experiments.E043_vol_managed discovery|validation|holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

import src  # noqa: F401
from src.data.store import HOLD, LOG, PROC
from src.data.xs_panel import build

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2018-01-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01"),
       "holdout": ("2025-01-01", "2026-11-01")}
COST, CAP = 5e-4, 3.0


def daily(sym, ho):
    k = pd.read_parquet(PROC / f"spot_{sym}_1h.parquet", columns=["close"]).close
    if ho:
        k = pd.concat([k, pd.read_parquet(HOLD / f"spot_{sym}_1h.parquet", columns=["close"]).close])
    k.index = k.index + pd.Timedelta(hours=1)
    p = k[k.index.hour == 0]
    return np.log(p[~p.index.duplicated()]).diff().asfreq("1D")


def funding_daily(ho):
    f = pd.read_parquet(PROC / "um_BTCUSDT_funding.parquet").funding_rate
    if ho:
        f = pd.concat([f, pd.read_parquet(HOLD / "um_BTCUSDT_funding.parquet").funding_rate])
    f.index = f.index.floor("h")
    return f.groupby(f.index.ceil("1D")).sum()          # funding settled in (d-1, d] -> day d


def managed(r, lo, hi, fund=None):
    mondays = pd.date_range(lo, hi, freq="W-MON", tz="UTC")
    rows = []
    for d, nxt in zip(mondays[:-1], mondays[1:]):
        past = r.loc[(r.index > d - pd.Timedelta(days=30)) & (r.index <= d)]
        fut = r.loc[(r.index > d) & (r.index <= nxt)]
        if past.notna().sum() < 25 or fut.notna().sum() < 6:
            continue
        rv = float((past.dropna() ** 2).sum())
        fsum = float(fund.reindex(fut.index).fillna(0).sum()) if fund is not None else 0.0
        rows.append(dict(week=d, rv=rv, ret=float(fut.sum()), fund=fsum))
    W = pd.DataFrame(rows).set_index("week")
    W["inv"] = 1 / W.rv
    return W


def stats_block(W, label, warm=None):
    m = W.inv * W.ret
    X = sm.add_constant(W.ret.values)
    ols = sm.OLS(m.values, X).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
    sr = lambda x: float(np.mean(x) / np.std(x, ddof=1) * np.sqrt(52))  # noqa: E731
    resid_sd = float(np.std(ols.resid, ddof=2))
    out = dict(weeks=len(W), alpha_t=round(float(ols.tvalues[0]), 2), beta=round(float(ols.params[1] * W.ret.std() / m.std()), 3),
               sharpe_unmanaged=round(sr(W.ret), 2), sharpe_managed=round(sr(m), 2),
               appraisal_ann=round(float(ols.params[0] / resid_sd * np.sqrt(52)), 2))
    # feasible economics: c from the expanding mean of past inverse RV (warm-up history allowed), cap, costs, funding
    hist = W.inv if warm is None else pd.concat([warm.inv, W.inv])
    c = 1 / hist.expanding().mean().shift(1)
    w = (c.reindex(W.index) * W.inv).clip(upper=CAP)
    turn = w.diff().abs().fillna(w.iloc[0] if len(w) else 0)
    net = w * W.ret - COST * turn - (w - 1).clip(lower=0) * W.fund
    out.update(feasible_mean_weight=round(float(w.mean()), 2), feasible_net_sharpe=round(sr(net.dropna()), 2),
               feasible_net_ann_pct=round(float(net.mean() * 52 * 100), 1), buyhold_ann_pct=round(float(W.ret.mean() * 52 * 100), 1),
               feasible_maxdd_pct=round(float((net.cumsum() - net.cumsum().cummax()).min() * 100), 1),
               buyhold_maxdd_pct=round(float((W.ret.cumsum() - W.ret.cumsum().cummax()).min() * 100), 1))
    return out


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_BTCUSDT/ETHUSDT_1h, top-20 panel, BTC funding\tH029 final holdout test (registry)\n")
    fund = funding_daily(ho)
    X = build(top_n=20, rank_min=1, symbols="all", include_holdout=ho)
    top20 = X["R"].where(X["U"]).mean(axis=1)
    res = {"partition": partition}
    warm_lo = pd.Timestamp("2018-01-01", tz="UTC")
    for name, r, f in (("BTC", daily("BTCUSDT", ho), fund), ("ETH", daily("ETHUSDT", ho), None), ("TOP20", top20, None)):
        W = managed(r, lo, hi, f)
        warm = managed(r, warm_lo, lo, f) if lo > warm_lo else None
        res[name] = stats_block(W, name, warm)
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E043_{partition}_results.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
