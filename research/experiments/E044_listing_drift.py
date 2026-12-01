"""E044 — H030: new Binance spot listings underperform over days +2..+62 (spec: REGISTRY H030).

Reproduce: python -m research.experiments.E044_listing_drift discovery|validation|holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E023_perp_listing_event import clustered_t
from src.data.store import HOLD, LOG, PROC
from src.data.xs_panel import STABLE, build

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2017-09-01", "2022-11-01"), "validation": ("2023-01-01", "2024-11-01"),
       "holdout": ("2025-01-01", "2026-09-01")}
PERP_MAP = json.loads((ROOT / "data/manifests/spot_perp_map_2026-11-29.json").read_text())["spot_to_perp"]
UNIV = set(json.loads((ROOT / "data/manifests/spot_usdt_universe_2026-11-29.json").read_text(encoding="utf-8"))["keep"]) - STABLE
COST = 0.0015


def first_day(prefix, sym, ho):
    for root in (PROC, HOLD) if ho else (PROC,):
        f = root / f"{prefix}_{sym}_1h.parquet"
        if f.exists():
            return pd.read_parquet(f, columns=["close"]).index[0].floor("1D")
    return None


def funding_sum(perp, a, b, ho):
    parts = []
    for root in (PROC, HOLD) if ho else (PROC,):
        f = root / f"um_{perp}_funding.parquet"
        if f.exists():
            parts.append(pd.read_parquet(f).funding_rate)
    if not parts:
        return 0.0
    f = pd.concat(parts)
    return float(f[(f.index > a) & (f.index <= b)].sum())


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_1h_all_universe, um first dates/funding\tH030 final holdout test (registry)\n")
    X = build(top_n=200, rank_min=1, symbols="all", include_holdout=ho, hold_only_symbols=ho)
    R, U, P = X["R"], X["U"], X["P"]
    mkt = R.where(U).mean(axis=1)
    ms = np.expm1(R).where(U).mean(axis=1)                     # amendment A1: simple EW market, compounded daily
    btc = P["BTCUSDT"]
    AB = R.sub(mkt, axis=0)
    try:
        from research.experiments.E041_inflation_factor import supply
        S = supply()
    except Exception:  # noqa: BLE001
        S = {}
    rows = []
    for s in sorted(UNIV):
        d0 = first_day("spot", s, ho)
        if d0 is None or not (lo <= d0 < hi) or s not in AB.columns:
            continue
        a, b = d0 + pd.Timedelta(days=2), d0 + pd.Timedelta(days=62)
        if b > AB.index[-1]:
            continue
        seg = AB.loc[(AB.index > a) & (AB.index <= b), s]
        rs = R.loc[(R.index > a) & (R.index <= b), s]
        if seg.notna().mean() < 0.8 or (rs.abs() > 1.5).any():
            continue
        p = PERP_MAP.get(s)
        pf = first_day("um", p, ho) if p else None
        perp = bool(pf is not None and pf <= a)
        em = np.nan
        if s in S:
            tot = S[s]["total"]
            if tot.index[0] <= a and tot.asof(a) > 0:
                em = float(tot.asof(a + pd.Timedelta(days=180)) - tot.asof(a)) / float(tot.asof(a))
        car = float(seg.sum())
        pa, pb = P[s].loc[:a].dropna(), P[s].loc[:b].dropna()
        rc = float(pb.iloc[-1] / pa.iloc[-1] - 1)
        rm = float(np.prod(1 + ms.loc[(ms.index > a) & (ms.index <= b)].fillna(0)) - 1)
        rb = float(btc.loc[:b].dropna().iloc[-1] / btc.loc[:a].dropna().iloc[-1] - 1)
        rows.append(dict(ticker=s, d0=d0, month=d0.strftime("%Y-%m"), car=car,
                         car_2_32=float(seg.loc[seg.index <= a + pd.Timedelta(days=30)].sum()),
                         car_32_92=float(AB.loc[(AB.index > a + pd.Timedelta(days=30)) & (AB.index <= a + pd.Timedelta(days=90)), s].sum())
                         if a + pd.Timedelta(days=90) <= AB.index[-1] else np.nan,
                         perp=perp, emis180=em, simple_ex=rc - rm, simple_ex_btc=rc - rb,
                         short_net=(rm - rc - 2 * COST + funding_sum(p, a, b, ho)) if perp else np.nan))
    D = pd.DataFrame(rows)
    D.to_csv(ROOT / f"research/experiments/E044_{partition}_events.csv", index=False)

    def blk(g, col="car"):
        g = g[g[col].notna()]
        if len(g) < 5:
            return dict(n=len(g))
        m, t = clustered_t(g[col] * 100, g.month)
        return dict(n=len(g), mean_pct=round(float(m), 2), t=round(float(t), 2), median_pct=round(float(g[col].median() * 100), 2))

    res = {"partition": partition, "primary": blk(D),
           "car_2_32": blk(D, "car_2_32"), "car_32_92": blk(D, "car_32_92"),
           "simple_excess_vs_market": blk(D, "simple_ex"), "simple_excess_vs_btc": blk(D, "simple_ex_btc"),
           "share_below_market": round(float((D.simple_ex < 0).mean()), 3),
           "no_perp": blk(D[~D.perp]), "with_perp": blk(D[D.perp]),
           "no_perp_simple": blk(D[~D.perp], "simple_ex"), "with_perp_simple": blk(D[D.perp], "simple_ex"),
           "by_year_mean_pct": {int(y): round(float(g.car.mean() * 100), 2) for y, g in D.groupby(D.d0.dt.year)}}
    E = D[D.emis180.notna()]
    if len(E) >= 15:
        E = E.assign(t3=pd.qcut(E.emis180.rank(method="first"), 3, labels=["low", "mid", "high"]))
        res["emission_terciles"] = {str(k): blk(g) for k, g in E.groupby("t3", observed=True)}
    sn = D.short_net.dropna()
    if len(sn):
        srt = sn.sort_values(ascending=False)
        res["perp_short_economics"] = dict(n=len(sn), mean_pct=round(float(sn.mean() * 100), 2), median_pct=round(float(sn.median() * 100), 2),
                                           hit=round(float((sn > 0).mean()), 3), worst_pct=round(float(sn.min() * 100), 1),
                                           top5_share=round(float(srt.head(5).sum() / srt.sum()), 2) if srt.sum() > 0 else None)
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E044_{partition}_results.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
