"""E046 — H032: perp-only new listings underperform over d0+2..d0+62 (spec: REGISTRY H032).

Reproduce: python -m research.experiments.E046_perp_only_listing early|validation|holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E023_perp_listing_event import clustered_t
from src.data.store import HOLD, LOG, PROC
from src.data.xs_panel import build

ROOT = Path(__file__).resolve().parents[2]
WIN = {"early": ("2019-09-01", "2022-11-01"), "validation": ("2023-01-01", "2024-11-01"),
       "holdout": ("2025-01-01", "2026-09-01")}
SYMS = json.loads((ROOT / "data/manifests/um_perps_2026-12-01.json").read_text())["crypto_perp_only"]
COST = 0.0015


def load(sym, ho, what="1h"):
    parts = []
    for root in (PROC, HOLD) if ho else (PROC,):
        f = root / f"um_{sym}_{what}.parquet"
        if f.exists():
            parts.append(pd.read_parquet(f))
    return pd.concat(parts).sort_index() if parts else None


def run(partition="validation"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tum perp-only 1h/funding, spot_1h_all_universe\tH032 final holdout test (registry)\n")
    X = build(top_n=200, rank_min=1, symbols="all", include_holdout=ho, hold_only_symbols=ho)
    R, U = X["R"], X["U"]
    mkt = R.where(U).mean(axis=1)
    ms = np.expm1(R).where(U).mean(axis=1)
    rows = []
    for s in SYMS:
        k = load(s, ho)
        if k is None or not len(k):
            continue
        d0 = k.index[0].floor("1D")
        if not (lo <= d0 < hi):
            continue
        c = k.close.copy()
        c.index = c.index + pd.Timedelta(hours=1)
        p = c[c.index.hour == 0]
        p = p[~p.index.duplicated()].asfreq("1D")
        a, b = d0 + pd.Timedelta(days=2), d0 + pd.Timedelta(days=62)
        if b > mkt.index[-1] or a not in p.index or pd.isna(p[a]):
            continue
        r = np.log(p).diff().loc[(p.index > a) & (p.index <= b)]
        if r.notna().sum() < 0.8 * 60 or (r.abs() > 1.5).any():
            continue
        ex = (r - mkt.reindex(r.index)).sum()
        pb = p.loc[:b].dropna().iloc[-1]
        rc = float(pb / p[a] - 1)
        rm = float(np.prod(1 + ms.loc[(ms.index > a) & (ms.index <= b)].fillna(0)) - 1)
        f = load(s, ho, "funding")
        fund = float(f.funding_rate[(f.index > a) & (f.index <= b)].sum()) if f is not None else 0.0
        rows.append(dict(ticker=s, d0=d0, month=d0.strftime("%Y-%m"), car=float(ex), simple_ex=rc - rm,
                         funding=fund, short_net=rm - rc - 2 * COST + fund))
    D = pd.DataFrame(rows)
    D.to_csv(ROOT / f"research/experiments/E046_{partition}_events.csv", index=False)

    def blk(col):
        g = D[D[col].notna()]
        if len(g) < 5:
            return dict(n=len(g))
        m, t = clustered_t(g[col] * 100, g.month)
        return dict(n=len(g), mean_pct=round(float(m), 2), t=round(float(t), 2), median_pct=round(float(g[col].median() * 100), 2))

    res = {"partition": partition, "primary": blk("car"), "simple_excess": blk("simple_ex"), "short_net": blk("short_net")}
    if len(D) >= 5:
        sn = D.short_net.sort_values(ascending=False)
        res.update(share_below_market=round(float((D.simple_ex < 0).mean()), 3), hit=round(float((D.short_net > 0).mean()), 3),
                   worst_pct=round(float(D.short_net.min() * 100), 1), mean_funding_pct=round(float(D.funding.mean() * 100), 2),
                   top5_share=round(float(sn.head(5).sum() / sn.sum()), 2) if sn.sum() > 0 else None,
                   by_year_mean_pct={int(y): round(float(g.car.mean() * 100), 2) for y, g in D.groupby(D.d0.dt.year)})
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E046_{partition}_results.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "validation")
