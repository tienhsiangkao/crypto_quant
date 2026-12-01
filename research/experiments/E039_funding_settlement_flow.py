"""E039 — H025: perp prices drift against the funding-paying side into each settlement (spec: REGISTRY H025).

Reproduce: python -m research.experiments.E039_funding_settlement_flow discovery|validation|holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from src.data.store import HOLD, LOG, PROC
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2020-01-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01"),
       "holdout": ("2025-01-01", "2026-11-01")}
TOP, MIN_N, AGE_H = 100, 20, 30 * 24


def load(partition):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    warm = lo - pd.Timedelta(days=45)
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tum_*_1h, um_*_funding\tH025 final holdout test (registry)\n")
    C, QV, F, SET = {}, {}, {}, {}
    for p in sorted(PROC.glob("um_*_1h.parquet")):
        s = p.name.split("_")[1]
        k = pd.read_parquet(p, columns=["close", "quote_volume"])
        fpath = PROC / f"um_{s}_funding.parquet"
        f = pd.read_parquet(fpath) if fpath.exists() else None
        if ho:
            if (HOLD / p.name).exists():
                k = pd.concat([k, pd.read_parquet(HOLD / p.name, columns=["close", "quote_volume"])])
            if (HOLD / f"um_{s}_funding.parquet").exists():
                f = pd.concat([x for x in (f, pd.read_parquet(HOLD / f"um_{s}_funding.parquet")) if x is not None])
        k = k[(k.index >= warm) & (k.index < hi)]
        if f is None or not len(k):
            continue
        f = f[(f.index >= warm - pd.Timedelta(days=2)) & (f.index < hi)]
        if not len(f):
            continue
        f.index = f.index.round("min").floor("h")
        f = f[~f.index.duplicated(keep="last")]
        C[s], QV[s] = k.close, k.quote_volume
        F[s] = f.funding_rate * 8 / f.funding_interval_hours.clip(lower=1)
        SET[s] = (f.index, f.funding_interval_hours)
    idx = pd.date_range(warm.floor("h"), hi - pd.Timedelta(hours=1), freq="h")
    C = pd.DataFrame(C).reindex(idx)
    QV = pd.DataFrame(QV).reindex(idx)
    return lo, hi, C, QV, F, SET


def run(partition="discovery"):
    lo, hi, C, QV, F, SET = load(partition)
    idx, cols = C.index, C.columns
    R = np.log(C).diff()
    # universe: age >= 30d of klines, top-100 by trailing-30d mean daily quote volume through the previous day
    age = C.notna().cumsum()
    dq = QV.resample("1D").sum(min_count=1).rolling(30, min_periods=20).mean().shift(1)
    rank = dq.rank(axis=1, ascending=False).reindex(idx.floor("1D")).set_axis(idx)
    # funding known strictly before hour h (settlements at times <= h - 1h), at most 24h stale
    Fh = pd.DataFrame({s: F[s].reindex(idx).ffill(limit=24) for s in cols})  # settlements on the hourly grid
    Fk = Fh.shift(1)
    U = (age >= AGE_H) & (rank <= TOP) & R.notna() & Fk.notna()
    # hour types from each perp's own settlement timestamps
    PRE = pd.DataFrame(False, index=idx, columns=cols)
    POST = pd.DataFrame(False, index=idx, columns=cols)
    for s in cols:
        t = SET[s][0]
        PRE[s] = idx.isin(t - pd.Timedelta(hours=1))
        POST[s] = idx.isin(t)
    OTH = ~(PRE | POST)
    inwin = (idx >= lo) & (idx < hi)

    def slopes(mask, X):
        M = mask & U
        n = M.sum(axis=1)
        x = X.where(M)
        if X is Fk:
            x = x.rank(axis=1, pct=True) - 0.5
        x = x.sub(x.mean(axis=1), axis=0)
        r = R.where(M)
        b = (x * r).sum(axis=1) / (x * x).sum(axis=1)
        return b.where(n >= MIN_N)

    def decile(mask):
        M = mask & U
        q = Fk.where(M).rank(axis=1, pct=True)
        r = R.where(M)
        top, bot = r.where(q > 0.9).mean(axis=1), r.where(q <= 0.1).mean(axis=1)
        return (top - bot).where(M.sum(axis=1) >= MIN_N)

    res = {"partition": partition}
    day = idx.floor("1D")
    for name, X in (("rank", Fk), ("raw", Fk * 1.0)):
        b = {k: slopes(m, X)[inwin] for k, m in (("pre", PRE), ("post", POST), ("other", OTH))}
        dly = {k: v.groupby(day[inwin]).mean() for k, v in b.items()}
        out = {}
        for k in ("pre", "post"):
            D = (dly[k] - dly["other"]).dropna()
            scale = 1e4  # bp per unit regressor (rank: top-minus-bottom ≈ 1 unit)
            out[f"D_{k}"] = dict(mean=round(float(D.mean() * scale), 3), t=round(float(nw_tstat(D.values, 5)), 2), days=len(D))
            out[f"level_{k}"] = round(float(dly[k].mean() * scale), 3)
        out["level_other"] = round(float(dly["other"].mean() * scale), 3)
        res[name] = out
    # decile economics (bp per settlement hour)
    dec = {k: decile(m)[inwin] for k, m in (("pre", PRE), ("post", POST), ("other", OTH))}
    dd = {k: v.groupby(day[inwin]).mean() for k, v in dec.items()}
    Dx = (dd["pre"] - dd["other"]).dropna()
    res["decile_bp"] = dict(pre_raw=round(float(dec["pre"].mean() * 1e4), 2), post_raw=round(float(dec["post"].mean() * 1e4), 2),
                            other_raw=round(float(dec["other"].mean() * 1e4), 2),
                            pre_excess=round(float(Dx.mean() * 1e4), 2), pre_excess_t=round(float(nw_tstat(Dx.values, 5)), 2),
                            pre_raw_t=round(float(nw_tstat(dec["pre"].dropna().values, 5)), 2),
                            breakeven_cost_per_side_bp_short_top_long_bottom=round(float(-dec["pre"].mean() * 1e4 / 4), 2))
    # natural experiment: 4h-interval perps in hours where 8h perps do not settle (pooled, descriptive)
    int4 = pd.DataFrame({s: SET[s][1].reindex(idx).ffill() for s in cols}) == 4
    off = pd.Series(((idx + pd.Timedelta(hours=1)).hour % 8) != 0, index=idx)
    xr = (Fk.where(U).rank(axis=1, pct=True) - 0.5)
    rr = R.where(U).sub(R.where(U).mean(axis=1), axis=0)
    m4 = (PRE & int4 & U).values & off.values[:, None] & inwin[:, None]
    m8 = (OTH & ~int4 & U).values & off.values[:, None] & inwin[:, None]
    nat = {}
    for nm, m in (("4h_pre", m4), ("8h_other_same_hours", m8)):
        x, r = xr.values[m], rr.values[m]
        ok = np.isfinite(x) & np.isfinite(r)
        nat[nm] = dict(n=int(ok.sum()), slope_bp=round(float((x[ok] * r[ok]).sum() / (x[ok] ** 2).sum() * 1e4), 3) if ok.sum() > 50 else None)
    res["natural_4h"] = nat
    # yearly primary
    b_pre, b_oth = slopes(PRE, Fk)[inwin], slopes(OTH, Fk)[inwin]
    Dy = (b_pre.groupby(day[inwin]).mean() - b_oth.groupby(day[inwin]).mean()).dropna()
    res["rank_D_pre_by_year_bp"] = {int(y): round(float(g.mean() * 1e4), 3) for y, g in Dy.groupby(Dy.index.year)}
    res["universe_mean"] = round(float(U[inwin].sum(axis=1).mean()), 1)
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E039_{partition}_results.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")


def minute_profile(partition="discovery"):
    """Registered descriptive secondary: BTC/ETH perp 1-minute returns x sign(previous funding), -60..+60 min."""
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    out = {}
    for s in ("BTCUSDT", "ETHUSDT"):
        c = pd.read_parquet(PROC / f"um_{s}_1m.parquet", columns=["close"]).close
        c = c[(c.index >= lo - pd.Timedelta(days=1)) & (c.index < hi)]
        r = np.log(c).diff()
        f = pd.read_parquet(PROC / f"um_{s}_funding.parquet").funding_rate
        f.index = f.index.round("min")
        f = f[(f.index >= lo) & (f.index < hi)]
        sig = np.sign(f.shift(1)).dropna()
        prof = {}
        for m in range(-60, 60):
            x = r.reindex(sig.index + pd.Timedelta(minutes=m)).values * sig.values  # bar opening m min from settlement
            prof[m] = np.nanmean(x)
        p = pd.Series(prof) * 1e4
        out[s] = dict(n=len(sig), pre60_bp=round(float(p.loc[-60:-1].sum()), 2), pre10_bp=round(float(p.loc[-10:-1].sum()), 2),
                      post10_bp=round(float(p.loc[0:9].sum()), 2), post60_bp=round(float(p.loc[0:59].sum()), 2))
    print(json.dumps(out, indent=1))
    return out
