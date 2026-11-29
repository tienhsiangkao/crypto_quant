"""E024 — Enlarged perp-listing sample (Binance ∪ Bybit) and a placebo test of the short-constraint
mechanism.

Coin c with Binance spot history. bn = first Binance USD-M perp day, by = first Bybit USDT perp day
(manifest data/manifests/bybit_perp_first_dates_2026-11-29.json).
  FIRST   : d0 = min(bn, by); requires >= 60 days of Binance spot before d0. venue = which came first.
  PLACEBO : d0 = bn where by <= bn - 30 days (coin already shortable on Bybit); >= 60 days spot.
Miller prediction: FIRST events show post-listing underperformance (more after run-ups); PLACEBO
events do not. "Sell-the-news / Binance attention" predicts PLACEBO also falls.
Measures (spot-based, as E023): CAR_mkt (minus equal-weight top-200 universe) over [-30,-1], [-3,-1],
[+1,+30]; high run-up subset uses the H010 cutoff runup_mkt >= 0.5398. Tradable proxy: short spot-
equivalent from day+1 to day+31 (00:00 UTC closes), BTC-hedged with pre-event beta, 30 bp/side,
funding NOT included (Bybit funding unavailable) -> column short30_proxy_bp.
Partition by d0: discovery < 2022-12-01; validation 2023-01-01..2024-11-30.
Holdout files are never read (Binance perps first listed >= 2025 are simply absent from data/processed).
Reproduce: python -m research.experiments.E024_multivenue_listing discovery
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from research.experiments.E023_perp_listing_event import clustered_t
from src.data.store import PROC
from src.data.xs_panel import build

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2019-01-01", "2022-12-01"), "validation": ("2023-01-01", "2024-12-01")}
CUT = 0.5398
COST = 30.0


def binance_first():
    M = json.loads((ROOT / "data/manifests/spot_perp_map_2026-11-29.json").read_text())["spot_to_perp"]
    out = {}
    for c, p in M.items():
        f = PROC / f"um_{p}_1h.parquet"
        if f.exists():
            out[c] = pd.read_parquet(f, columns=["close"]).index[0].floor("1D")
    return out


def run(partition="discovery"):
    X = build(top_n=200, rank_min=1, symbols="all")
    R, U = X["R"], X["U"]
    mkt = R.where(U).mean(axis=1)
    rb = R["BTCUSDT"]
    bn = binance_first()
    by_raw = json.loads((ROOT / "data/manifests/bybit_perp_first_dates_2026-11-29.json").read_text())["by_base"]
    by = {b + "USDT": pd.Timestamp(v["first_trade_date"], tz="UTC") for b, v in by_raw.items()}
    lo, hi = (pd.Timestamp(x, tz="UTC") for x in WIN[partition])
    events = []
    for c in R.columns:
        if c == "BTCUSDT":
            continue
        r = R[c]
        s0 = r.first_valid_index()
        if s0 is None:
            continue
        b1, y1 = bn.get(c), by.get(c)
        cands = [(d, v) for d, v in ((b1, "binance"), (y1, "bybit")) if d is not None]
        if cands:
            d0, venue = min(cands)
            events.append((c, d0, "FIRST", venue))
        if b1 is not None and y1 is not None and y1 <= b1 - pd.Timedelta(days=30):
            events.append((c, b1, "PLACEBO", "binance_after_bybit"))
    rows = []
    for c, d0, kind, venue in events:
        if not (lo <= d0 < hi) or d0 not in R.index:
            continue
        r = R[c]
        if (d0 - r.first_valid_index()).days < 60:
            continue
        i0 = R.index.get_loc(d0)
        if i0 + 31 >= len(R):
            continue
        pre = slice(i0 - 90, i0 - 30)
        rr, bb = r.iloc[pre], rb.iloc[pre]
        ok = rr.notna() & bb.notna()
        beta = float(np.cov(rr[ok], bb[ok])[0, 1] / bb[ok].var()) if ok.sum() > 30 else 1.0
        ab = r - mkt

        def car(a, s, e):
            seg = a.iloc[i0 + s: i0 + e + 1]
            return float(seg.sum()) if seg.notna().sum() >= 0.8 * (e - s + 1) else np.nan

        raw30 = r.iloc[i0 + 1: i0 + 31].sum() if r.iloc[i0 + 1: i0 + 31].notna().sum() >= 24 else np.nan
        btc30 = rb.iloc[i0 + 1: i0 + 31].sum()
        short_proxy = (-(np.expm1(raw30)) + beta * np.expm1(btc30)) * 1e4 - 2 * COST if np.isfinite(raw30) else np.nan
        rows.append(dict(coin=c, d0=d0, month=d0.strftime("%Y-%m"), kind=kind, venue=venue,
                         runup_mkt=car(ab, -30, -1), ann_mkt=car(ab, -3, -1), post30_mkt=car(ab, 1, 30),
                         post7_mkt=car(ab, 1, 7), short30_proxy_bp=short_proxy))
    D = pd.DataFrame(rows)
    D.to_csv(ROOT / f"research/experiments/E024_{partition}_events.csv", index=False)
    res = {"partition": partition}

    def block(g):
        out = {"n": len(g)}
        for col in ("runup_mkt", "ann_mkt", "post7_mkt", "post30_mkt"):
            m, t = clustered_t(g[col] * 1e4, g.month)
            out[col] = dict(mean_bp=round(m, 1) if np.isfinite(m) else None, t=round(t, 2) if np.isfinite(t) else None,
                            median_bp=round(float(g[col].median() * 1e4), 1) if len(g) else None)
        x = g.short30_proxy_bp.dropna()
        out["short30_proxy"] = dict(mean_bp=round(float(x.mean()), 1) if len(x) else None,
                                    median_bp=round(float(x.median()), 1) if len(x) else None,
                                    hit=round(float((x > 0).mean()), 3) if len(x) else None,
                                    t=round(clustered_t(g.short30_proxy_bp, g.month)[1], 2) if len(x) >= 5 else None)
        return out

    for name, g in (("FIRST_all", D[D.kind == "FIRST"]),
                    ("FIRST_binance", D[(D.kind == "FIRST") & (D.venue == "binance")]),
                    ("FIRST_bybit", D[(D.kind == "FIRST") & (D.venue == "bybit")]),
                    ("PLACEBO", D[D.kind == "PLACEBO"])):
        res[name] = block(g)
        res[name + "_HIGH"] = block(g[g.runup_mkt >= CUT])
    print(json.dumps(res, indent=1, default=float))
    (ROOT / f"research/experiments/E024_{partition}_results.json").write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
