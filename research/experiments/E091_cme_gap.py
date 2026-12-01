"""E091 — H073: the CME weekend gap reverses during the following CME week (spec: REGISTRY H073).

Reproduce: python -m research.experiments.E091_cme_gap discovery|validation|holdout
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
WIN = {"discovery": ("2018-01-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01"), "holdout": ("2025-01-01", "2026-11-01")}
COST = 5e-4


def bars(sym, ho):
    k = pd.read_parquet(PROC / f"spot_{sym}_1h.parquet", columns=["high", "low", "close"])
    if ho:
        k = pd.concat([k, pd.read_parquet(HOLD / f"spot_{sym}_1h.parquet", columns=["high", "low", "close"])])
    k = k[~k.index.duplicated()].sort_index()
    k.index = k.index + pd.Timedelta(hours=1)          # index = bar close time; close at T = price at T
    return k.asfreq("1h")


def px(k, t):
    v = k.close.get(t, np.nan)
    return float(v)


def touched(k, a, b, level):
    """True if any hourly bar closing in (a, b] trades through level."""
    w = k.loc[(k.index > a) & (k.index <= b)]
    return bool(((w.low <= level) & (w.high >= level)).any()), w


def weeks(k, lo, hi):
    rows = []
    for fri in pd.date_range(lo, hi, freq="W-FRI", tz="UTC"):
        F = fri + pd.Timedelta(hours=22)
        S = F + pd.Timedelta(hours=49)                  # Sunday 23:00
        Fn = F + pd.Timedelta(days=7)
        if Fn >= hi:
            continue
        pF, pS, pN = px(k, F), px(k, S), px(k, Fn)
        if not all(np.isfinite([pF, pS, pN])):
            continue
        fill, w = touched(k, S, Fn, pF)
        # placebo: Tuesday 22:00 -> Thursday 23:00 of the same CME week, fill within the next 5 days
        A = F + pd.Timedelta(days=4)
        B = A + pd.Timedelta(hours=49)
        pA, pB = px(k, A), px(k, B)
        pfill, _ = touched(k, B, B + pd.Timedelta(days=5), pA) if np.isfinite(pA) and np.isfinite(pB) else (np.nan, None)
        # fade trade for |W| > 1%: exit at first hourly close beyond F, else at Fn
        W = np.log(pS / pF)
        trade = np.nan
        if abs(W) > 0.01:
            side = -np.sign(W)
            c = w.close.dropna()
            hit = c[(c - pF) * np.sign(W) <= 0]
            pe = float(hit.iloc[0]) if len(hit) else pN
            trade = side * (pe / pS - 1) - 2 * COST
        rows.append(dict(F=F, W=W, Y=np.log(pN / pS), fill=fill, pW=np.log(pB / pA) if np.isfinite(pA) else np.nan,
                         pfill=pfill, trade=trade))
    return pd.DataFrame(rows).set_index("F")


def ols(D, y="Y", x="W"):
    D = D.dropna(subset=[y, x])
    m = sm.OLS(D[y], sm.add_constant(D[x])).fit(cov_type="HAC", cov_kwds={"maxlags": 2})
    return dict(n=len(D), slope=round(float(m.params[x]), 3), t=round(float(m.tvalues[x]), 2))


def prop(a, b):
    a, b = a.dropna().astype(float), b.dropna().astype(float)
    p = (a.sum() + b.sum()) / (len(a) + len(b))
    z = (a.mean() - b.mean()) / np.sqrt(p * (1 - p) * (1 / len(a) + 1 / len(b)))
    return dict(weekend=round(float(a.mean()), 3), placebo=round(float(b.mean()), 3), z=round(float(z), 2), n=(len(a), len(b)))


def analyse(sym, lo, hi, ho):
    D = weeks(bars(sym, ho), lo, hi)
    out = {"weeks": len(D), "W_abs_mean_pct": round(float(D.W.abs().mean() * 100), 2), "primary": ols(D)}
    big = D[D.W.abs() > 0.01]
    out["abs_W_gt_1pct"] = ols(big)
    out["fill_rate"] = prop(D.fill, D.pfill)
    pb = D[D.pW.abs() > 0.01]
    out["fill_rate_gt_1pct"] = prop(big.fill, pb.pfill)
    t = big.trade.dropna()
    out["fade_trade"] = dict(n=len(t), mean_pct=round(float(t.mean() * 100), 2), median_pct=round(float(t.median() * 100), 2),
                             worst_pct=round(float(t.min() * 100), 1), hit=round(float((t > 0).mean()), 3),
                             t=round(float(t.mean() / t.std(ddof=1) * np.sqrt(len(t))), 2))
    out["by_year"] = {str(y): ols(g) for y, g in D.groupby(D.index.year)}
    return out


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_BTCUSDT_1h, spot_ETHUSDT_1h\tH073 final holdout test (registry)\n")
    res = {"partition": partition, "BTCUSDT": analyse("BTCUSDT", lo, hi, ho), "ETHUSDT": analyse("ETHUSDT", lo, hi, ho)}
    res["primary"] = res["BTCUSDT"]["primary"]
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E091_{partition}_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
