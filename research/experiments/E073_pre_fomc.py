"""E073 — H055: pre-FOMC drift in BTC (spec: REGISTRY H055).

Event window (T-24h, T], T = 14:00 America/New_York on the statement day (18:00 or 19:00 UTC by DST). Control windows end
at 14:00 New York time on every other day of the partition, excluding days within +-2 days of any statement — i.e. the same
UTC hour as events in the same DST season.
Reproduce: python -m research.experiments.E073_pre_fomc discovery|validation|holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

import src  # noqa: F401
from src.data.store import HOLD, LOG, PROC
from src.data.xs_panel import build

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2017-08-20", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01"), "holdout": ("2025-01-01", "2026-11-01")}
COST = 5e-4
FOMC = json.loads((ROOT / "data/manifests/fomc_statement_dates.json").read_text(encoding="utf-8"))


def closes(sym, ho):
    parts = [pd.read_parquet(r / f"spot_{sym}_1h.parquet", columns=["close"]).close
             for r in ((PROC, HOLD) if ho else (PROC,)) if (r / f"spot_{sym}_1h.parquet").exists()]
    c = pd.concat(parts)
    c = c[~c.index.duplicated()].sort_index()
    c.index = c.index + pd.Timedelta(hours=1)
    return np.log(c.asfreq("1h"))


def ny14(day):
    return pd.Timestamp(f"{day} 14:00", tz="America/New_York").tz_convert("UTC")


def welch(a, b):
    a, b = np.asarray(a), np.asarray(b)
    t = stats.ttest_ind(a, b, equal_var=False, nan_policy="omit")
    return dict(n_event=int(np.isfinite(a).sum()), event_mean_bp=round(float(np.nanmean(a) * 1e4), 1),
                control_mean_bp=round(float(np.nanmean(b) * 1e4), 1), diff_bp=round(float((np.nanmean(a) - np.nanmean(b)) * 1e4), 1),
                t=round(float(t.statistic), 2), share_pos=round(float((a[np.isfinite(a)] > 0).mean()), 2))


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_BTCUSDT_1h, spot_ETHUSDT_1h, spot_1h_top50\tH055 final holdout test (registry)\n")
    ev_days = [d for d in FOMC["scheduled"] if lo <= pd.Timestamp(d, tz="UTC") < hi]
    excl = set()
    for d in FOMC["scheduled"] + FOMC["unscheduled_statements"]:
        for k in range(-2, 3):
            excl.add((pd.Timestamp(d) + pd.Timedelta(days=k)).strftime("%Y-%m-%d"))
    ctl_days = [d.strftime("%Y-%m-%d") for d in pd.date_range(lo + pd.Timedelta(days=1), hi - pd.Timedelta(days=2), freq="1D")
                if d.strftime("%Y-%m-%d") not in excl]
    TE, TC = [ny14(d) for d in ev_days], [ny14(d) for d in ctl_days]
    H = pd.Timedelta(hours=24)

    def win(c, T, pre=True):
        return np.array([(c.get(t, np.nan) - c.get(t - H, np.nan)) if pre else (c.get(t + H, np.nan) - c.get(t, np.nan)) for t in T], float)

    res = {"partition": partition, "events": ev_days}
    btc, eth = closes("BTCUSDT", ho), closes("ETHUSDT", ho)
    res["primary_btc_pre"] = welch(win(btc, TE), win(btc, TC))
    res["btc_post"] = welch(win(btc, TE, False), win(btc, TC, False))
    res["eth_pre"] = welch(win(eth, TE), win(eth, TC))
    X = build(top_n=50, rank_min=1, symbols="all", include_holdout=ho, hold_only_symbols=ho)
    U = X["U"]
    need = sorted({s for t in TE + TC for s in U.columns[U.loc[t.floor("1D") - pd.Timedelta(days=1)]]
                   if t.floor("1D") - pd.Timedelta(days=1) in U.index})
    C = {s: closes(s, ho) for s in need}

    def ew(T, pre=True):
        out = []
        for t in T:
            d0 = t.floor("1D") - pd.Timedelta(days=1)
            if d0 not in U.index:
                out.append(np.nan)
                continue
            r = [(C[s].get(t, np.nan) - C[s].get(t - H, np.nan)) if pre else (C[s].get(t + H, np.nan) - C[s].get(t, np.nan)) for s in U.columns[U.loc[d0]]]
            out.append(np.nanmean(np.array(r, float)) if r else np.nan)
        return np.array(out)

    res["top50_ew_pre"] = welch(ew(TE), ew(TC))
    a = win(btc, TE)
    n_years = (hi - lo).days / 365.25
    res["event_only_long_btc"] = dict(total_log_pct=round(float(np.nansum(a - 2 * COST) * 100), 1),
                                      per_year_pct=round(float(np.nansum(a - 2 * COST) / n_years * 100), 1))
    res["event_detail_bp"] = {d: round(float(x * 1e4), 0) for d, x in zip(ev_days, a)}
    print(json.dumps({k: v for k, v in res.items() if k not in ("events", "event_detail_bp")}, indent=1))
    (ROOT / f"research/experiments/E073_{partition}_results.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
