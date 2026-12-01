"""E099 — H081: pumped coins keep underperforming over days 4-30 after the pump (spec: REGISTRY H081).

Uses E095 event files. Reproduce: python -m research.experiments.E099_post_pump_month discovery|validation|holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E095_pump_reversal import H, WIN, load
from src.data.store import LOG
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]


def dstat(D, col):
    x = D.groupby(D.t.dt.floor("1D"))[col].mean().dropna()
    return dict(events=int(D[col].notna().sum()), mean_pct=round(float(D[col].mean() * 100), 2), median_pct=round(float(D[col].median() * 100), 2),
                share_neg=round(float((D[col] < 0).mean()), 3), t_daily_nw30=round(float(nw_tstat(x.values, 30)), 2))


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_*_1h (event coins) + BTC\tH081 final holdout test (registry)\n")
    E = pd.read_csv(ROOT / f"research/experiments/E095_{partition}_events.csv", parse_dates=["t"]).sort_values(["sym", "t"])
    E["first30"] = E.groupby("sym").t.diff().isna() | (E.groupby("sym").t.diff() > pd.Timedelta(days=30))
    btc = np.log(load("spot_BTCUSDT_1h.parquet", ho, ["close"]).close).diff()
    rows = []
    for s, g in E.groupby("sym"):
        k = load(f"spot_{s}_1h.parquet", ho, ["close"]).close
        ab = np.log(k).diff() - btc.reindex(k.index)
        for r in g.itertuples():
            a, b = r.t + 74 * H, r.t + 721 * H
            if b + H >= hi:
                continue
            w = ab.loc[a:b]
            if w.notna().sum() < 0.9 * 648:
                continue
            pe, px = k.get(r.t + 73 * H, np.nan), k.get(b, np.nan)
            bs = np.expm1(btc.loc[a:b].sum())
            rows.append(dict(t=r.t, sym=s, perp=r.perp, first30=r.first30, car30=float(w.sum()),
                             ab_simple=float(px / pe - 1 - bs) if np.isfinite(pe) and np.isfinite(px) else np.nan))
    D = pd.DataFrame(rows)
    P = D[D.first30]
    res = {"partition": partition, "primary_first_in_30d": dstat(P, "car30"), "all_events": dstat(D, "car30"),
           "with_perp": dstat(P[P.perp.astype(str) == "True"], "car30"), "no_perp": dstat(P[P.perp.astype(str) != "True"], "car30"),
           "descriptive_simple_ab": dstat(P, "ab_simple")}
    res["by_year"] = {int(y): dstat(g, "car30") for y, g in P.groupby(P.t.dt.year)}
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E099_{partition}_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
