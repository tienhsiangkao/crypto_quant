"""E100 — H082 stealth-volume events and H083 quiet price jumps (spec: REGISTRY H082, H083).

Reproduce: python -m research.experiments.E100_volume_events discovery|validation|holdout [stealth|quiet]
(holdout only for stealth, H082).
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

import src  # noqa: F401
from research.experiments.E095_pump_reversal import H, WIN, daystat, load, perp_start
from src.data.store import HOLD, LOG, PROC
from src.data.xs_panel import STABLE

ROOT = Path(__file__).resolve().parents[2]


def condition(mode, r, qv, med):
    if mode == "stealth":
        r24 = r.rolling(24, min_periods=20).sum().shift(1)
        return (qv > 10 * med) & (r.abs() < 0.02) & (r24.abs() < 0.05)
    return (r > 0.15) & (qv < 3 * med)


def events(mode, lo, hi, ho):
    btc = np.log(load("spot_BTCUSDT_1h.parquet", ho, ["close"]).close).diff()
    files = {f.name for f in PROC.glob("spot_*_1h.parquet")} | ({f.name for f in HOLD.glob("spot_*_1h.parquet")} if ho else set())
    cand, data = [], {}
    for name in sorted(files):
        s = name.split("_")[1]
        if s in STABLE or s in ("BTCUSDT", "ETHUSDT"):
            continue
        k = load(name, ho, ["close", "quote_volume"])
        r = np.log(k.close).diff()
        med = k.quote_volume.rolling(168, min_periods=100).median().shift(1)
        first = k.close.first_valid_index()
        ev = condition(mode, r, k.quote_volume, med) & (r.index >= first + pd.Timedelta(days=30)) & (r.index >= lo) & (r.index + 75 * H < hi)
        ts = r.index[ev.fillna(False).values]
        if len(ts):
            data[s] = (k, r, med)
            cand += [(t, s) for t in ts]
    C = pd.DataFrame(cand, columns=["t", "sym"])
    crowded = set(C.t.value_counts()[lambda x: x >= 5].index)
    rows, n_cluster = [], 0
    for s, g in C.groupby("sym"):
        k, r, med = data[s]
        ab = r - btc.reindex(r.index)
        ps, last = None, None
        for t in sorted(g.t):
            if last is not None and t < last + 72 * H:
                continue
            last = t
            if t in crowded:
                n_cluster += 1
                continue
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
    return pd.DataFrame(rows), n_cluster


def run(partition="discovery", mode="stealth"):
    assert not (partition == "holdout" and mode != "stealth"), "H083 has no holdout test"
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_*_1h (all) + um_*_1h starts\tH082 final holdout test (registry)\n")
    D, ncl = events(mode, lo, hi, ho)
    D.to_csv(ROOT / f"research/experiments/E100_{mode}_{partition}_events.csv", index=False)
    res = {"partition": partition, "mode": mode, "events": len(D), "excluded_cluster_hours": ncl, "symbols": int(D.sym.nunique()),
           "vol_mult_median": round(float(D.vmult.median()), 1), "event_hour_ret_median_pct": round(float(np.expm1(D.r0.median()) * 100), 2),
           "car72": daystat(D, "car72"), "car24": daystat(D, "car24"), "h1_bar": daystat(D, "r1"),
           "with_perp": daystat(D[D.perp], "car72"), "no_perp": daystat(D[~D.perp], "car72"),
           "descriptive_simple_ab72": daystat(D, "ab_simple")}
    res["by_year_car72"] = {int(y): daystat(g, "car72") for y, g in D.groupby(D.t.dt.year)}
    if mode == "quiet":
        P = pd.read_csv(ROOT / f"research/experiments/E095_{partition}_events.csv")
        tt = stats.ttest_ind(D.car72, P.car72, equal_var=False)
        res["primary_quiet_minus_pump"] = dict(quiet_mean_pct=round(float(D.car72.mean() * 100), 2), pump_mean_pct=round(float(P.car72.mean() * 100), 2),
                                               diff_pct=round(float((D.car72.mean() - P.car72.mean()) * 100), 2), welch_t=round(float(tt.statistic), 2))
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E100_{mode}_{partition}_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery", sys.argv[2] if len(sys.argv) > 2 else "stealth")
