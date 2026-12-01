"""E045 — H031: stop-loss short of new spot listings vs the basket (spec: REGISTRY H031).

Reproduce: python -m research.experiments.E045_listing_short_stop discovery|validation
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E023_perp_listing_event import clustered_t
from src.data.store import PROC
from src.data.xs_panel import build

ROOT = Path(__file__).resolve().parents[2]
PERP_MAP = json.loads((ROOT / "data/manifests/spot_perp_map_2026-11-29.json").read_text())["spot_to_perp"]
COST, SLIP = 0.0015, 0.01
STOPS = {"S30": 0.3, "S50": 0.5, "S100": 1.0, "none": None}


def funding(perp, a, b):
    f = PROC / f"um_{perp}_funding.parquet"
    if not f.exists():
        return 0.0
    x = pd.read_parquet(f).funding_rate
    return float(x[(x.index > a) & (x.index <= b)].sum())


def run(partition="discovery"):
    ev = pd.read_csv(ROOT / f"research/experiments/E044_{partition}_events.csv", parse_dates=["d0"])
    if partition == "discovery":
        ev = ev[ev.d0 >= pd.Timestamp("2019-01-01", tz="UTC")]
    else:
        ev = ev[ev.perp]
    X = build(top_n=200, rank_min=1, symbols="all")
    R, U, P = X["R"], X["U"], X["P"]
    ms = np.expm1(R).where(U).mean(axis=1)
    rows = []
    for r in ev.itertuples():
        a, b = r.d0 + pd.Timedelta(days=2), r.d0 + pd.Timedelta(days=62)
        h = pd.read_parquet(PROC / f"spot_{r.ticker}_1h.parquet", columns=["high", "close"])
        h = h[(h.index >= a) & (h.index < b)]
        p0 = P.at[a, r.ticker] if a in P.index else np.nan
        if not np.isfinite(p0) or not len(h):
            continue
        pb = P[r.ticker].loc[:b].dropna().iloc[-1]
        out = dict(ticker=r.ticker, month=r.month, d0=r.d0)
        for nm, S in STOPS.items():
            hit = h.index[h.high >= p0 * (1 + S)] if S is not None else []
            if len(hit):
                t_stop = hit[0]
                coin = S * (1 + SLIP) + SLIP           # short loss: cover at p0*(1+S)*1.01
                close_day = (t_stop + pd.Timedelta(hours=1)).ceil("1D")
                end, stopped = close_day, True
            else:
                coin, end, stopped = pb / p0 - 1, b, False
            mkt = float(np.prod(1 + ms.loc[(ms.index > a) & (ms.index <= end)].fillna(0)) - 1)
            fund = funding(PERP_MAP.get(r.ticker, r.ticker), a, end) if partition != "discovery" else 0.0
            out[nm] = mkt - coin - 2 * COST + fund
            out[f"{nm}_stopped"] = stopped
        rows.append(out)
    D = pd.DataFrame(rows)
    D.to_csv(ROOT / f"research/experiments/E045_{partition}_trades.csv", index=False)
    res = {"partition": partition, "n": len(D)}
    for nm in STOPS:
        x = D[nm]
        m, t = clustered_t(x * 100, D.month)
        res[nm] = dict(mean_pct=round(float(m), 2), t=round(float(t), 2), median_pct=round(float(x.median() * 100), 2),
                       hit=round(float((x > 0).mean()), 3), worst_pct=round(float(x.min() * 100), 1),
                       mean_over_sd=round(float(x.mean() / x.std(ddof=1)), 3),
                       stop_rate=round(float(D[f"{nm}_stopped"].mean()), 3))
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E045_{partition}_results.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
