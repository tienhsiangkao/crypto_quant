"""E097 — H079: hourly crash events in small coins rebound over the next 72 hours (spec: REGISTRY H079).

Mirror of E095. Reproduce: python -m research.experiments.E097_crash_rebound discovery|validation|holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E095_pump_reversal import H, WIN, daystat, load, perp_start
from src.data.store import HOLD, LOG, PROC
from src.data.xs_panel import STABLE

ROOT = Path(__file__).resolve().parents[2]


def events(lo, hi, ho):
    btc = np.log(load("spot_BTCUSDT_1h.parquet", ho, ["close"]).close).diff()
    files = {f.name for f in PROC.glob("spot_*_1h.parquet")} | ({f.name for f in HOLD.glob("spot_*_1h.parquet")} if ho else set())
    rows, excluded = [], 0
    for name in sorted(files):
        s = name.split("_")[1]
        if s in STABLE or s in ("BTCUSDT", "ETHUSDT"):
            continue
        k = load(name, ho, ["close", "quote_volume"])
        r = np.log(k.close).diff()
        med = k.quote_volume.rolling(168, min_periods=100).median().shift(1)
        first = k.close.first_valid_index()
        ev = (r < -0.15) & (k.quote_volume > 10 * med) & (r.index >= first + pd.Timedelta(days=30)) & (r.index >= lo) & (r.index + 75 * H < hi)
        ab = r - btc.reindex(r.index)
        ps, last = None, None
        for t in r.index[ev.fillna(False).values]:
            if last is not None and t < last + 72 * H:
                continue
            last = t
            if r[t] < -1.0:
                excluded += 1
                continue
            w = ab.loc[t + 2 * H: t + 73 * H]
            if w.notna().sum() < 60:
                continue
            if ps is None:
                ps = perp_start(s, ho) or pd.Timestamp("2100-01-01", tz="UTC")
            c = k.close
            pe, px = c.get(t + H, np.nan), c.get(t + 73 * H, np.nan)
            be, bx = btc.loc[: t + H].sum(), btc.loc[: t + 73 * H].sum()
            rows.append(dict(t=t, sym=s, r0=float(r[t]), btc0=float(btc.get(t, np.nan)), vmult=float(k.quote_volume[t] / med[t]),
                             r1=float(ab.get(t + H, np.nan)), car72=float(w.sum()), car24=float(ab.loc[t + 2 * H: t + 25 * H].sum()),
                             perp=bool(ps < t),
                             ab_simple=float((px / pe - 1) - np.expm1(bx - be)) if np.isfinite(pe) and np.isfinite(px) else np.nan))
    return pd.DataFrame(rows), excluded


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_*_1h (all) + um_*_1h starts\tH079 final holdout test (registry)\n")
    D, excl = events(lo, hi, ho)
    D.to_csv(ROOT / f"research/experiments/E097_{partition}_events.csv", index=False)
    mkt = D.btc0 < np.log(0.97)
    res = {"partition": partition, "events": len(D), "excluded_below_minus63pct": excl, "symbols": int(D.sym.nunique()),
           "event_hour_ret_median_pct": round(float(np.expm1(D.r0.median()) * 100), 1), "vol_mult_median": round(float(D.vmult.median()), 1),
           "h1_bar": daystat(D, "r1"), "primary_car72": daystat(D, "car72"), "car24": daystat(D, "car24"),
           "no_perp": daystat(D[~D.perp], "car72"), "with_perp": daystat(D[D.perp], "car72"),
           "btc_fell_3pct": daystat(D[mkt], "car72") if mkt.sum() > 1 else None, "idiosyncratic": daystat(D[~mkt], "car72"),
           "descriptive_simple_ab72": daystat(D, "ab_simple")}
    res["by_year_car72"] = {int(y): daystat(g, "car72") for y, g in D.groupby(D.t.dt.year)}
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E097_{partition}_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
