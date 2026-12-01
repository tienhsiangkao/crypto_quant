"""E095 — H078: hourly pump events in small coins reverse over the next 72 hours (spec: REGISTRY H078).

Reproduce: python -m research.experiments.E095_pump_reversal discovery|validation|holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E044_listing_drift import PERP_MAP
from src.data.store import HOLD, LOG, PROC
from src.data.xs_panel import STABLE
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2018-01-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01"), "holdout": ("2025-01-01", "2026-11-01")}
COST = 0.0050           # 20 bp per side on the coin + 10 bp hedge, round trip
H = pd.Timedelta(hours=1)


def load(name, ho, cols):
    parts = [pd.read_parquet(p, columns=cols) for p in ([PROC / name] if (PROC / name).exists() else []) +
             ([HOLD / name] if ho and (HOLD / name).exists() else [])]
    if not parts:
        return None
    k = pd.concat(parts)
    return k[~k.index.duplicated()].sort_index().asfreq("1h")


def perp_start(sym, ho):
    p = PERP_MAP.get(sym)
    if not p:
        return None
    k = load(f"um_{p}_1h.parquet", ho, ["close"])
    return None if k is None else k.close.first_valid_index()


def events(lo, hi, ho):
    btc = np.log(load("spot_BTCUSDT_1h.parquet", ho, ["close"]).close).diff()
    files = {f.name for f in PROC.glob("spot_*_1h.parquet")} | ({f.name for f in HOLD.glob("spot_*_1h.parquet")} if ho else set())
    rows = []
    for name in sorted(files):
        s = name.split("_")[1]
        if s in STABLE or s in ("BTCUSDT", "ETHUSDT"):
            continue
        k = load(name, ho, ["close", "quote_volume"])
        r = np.log(k.close).diff()
        med = k.quote_volume.rolling(168, min_periods=100).median().shift(1)
        first = k.close.first_valid_index()
        ev = (r > 0.15) & (k.quote_volume > 10 * med) & (r.index >= first + pd.Timedelta(days=30)) & (r.index >= lo) & (r.index + 75 * H < hi)
        ab = r - btc.reindex(r.index)
        ps, last = None, None
        for t in r.index[ev.fillna(False).values]:
            if last is not None and t < last + 72 * H:
                continue
            last = t
            w = ab.loc[t + 2 * H: t + 73 * H]
            if w.notna().sum() < 60:
                continue
            if ps is None:
                ps = perp_start(s, ho) or pd.Timestamp("2100-01-01", tz="UTC")
            c = k.close
            pe, px = c.get(t + H, np.nan), c.get(t + 73 * H, np.nan)
            be, bx = btc.loc[: t + H].sum(), btc.loc[: t + 73 * H].sum()
            rows.append(dict(t=t, sym=s, r0=float(r[t]), vmult=float(k.quote_volume[t] / med[t]), r1=float(ab.get(t + H, np.nan)),
                             car72=float(w.sum()), car24=float(ab.loc[t + 2 * H: t + 25 * H].sum()), perp=bool(ps < t),
                             ab_simple=float((px / pe - 1) - np.expm1(bx - be)) if np.isfinite(pe) and np.isfinite(px) else np.nan))
    D = pd.DataFrame(rows)
    D["short_net"] = -D.ab_simple - COST
    return D


def daystat(D, col):
    x = D.groupby(D.t.dt.floor("1D"))[col].mean().dropna()
    return dict(events=int(D[col].notna().sum()), days=len(x), mean_pct=round(float(D[col].mean() * 100), 2),
                median_pct=round(float(D[col].median() * 100), 2), share_neg=round(float((D[col] < 0).mean()), 3),
                t_daily=round(float(nw_tstat(x.values, 3)), 2))


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_*_1h (all) + um_*_1h starts\tH078 final holdout test (registry)\n")
    D = events(lo, hi, ho)
    D.to_csv(ROOT / f"research/experiments/E095_{partition}_events.csv", index=False)
    res = {"partition": partition, "events": len(D), "symbols": int(D.sym.nunique()),
           "event_hour_ret_median_pct": round(float(np.expm1(D.r0.median()) * 100), 1), "vol_mult_median": round(float(D.vmult.median()), 1),
           "h1_bar": daystat(D, "r1"), "primary_car72": daystat(D, "car72"), "car24": daystat(D, "car24"),
           "no_perp": daystat(D[~D.perp], "car72"), "with_perp": daystat(D[D.perp], "car72")}
    res["descriptive_simple_ab72_all"] = daystat(D, "ab_simple")      # added before validation (A2), not a gate
    res["descriptive_simple_ab72_no_perp"] = daystat(D[~D.perp], "ab_simple")
    res["by_year_car72"] = {int(y): daystat(g, "car72") for y, g in D.groupby(D.t.dt.year)}
    S = D[D.perp].short_net.dropna()
    if len(S):
        res["perp_short_btc_hedged_simple"] = dict(n=len(S), mean_pct=round(float(S.mean() * 100), 2), median_pct=round(float(S.median() * 100), 2),
                                                   worst_pct=round(float(S.min() * 100), 1), hit=round(float((S > 0).mean()), 3),
                                                   t=round(float(S.mean() / S.std(ddof=1) * np.sqrt(len(S))), 2))
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E095_{partition}_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
