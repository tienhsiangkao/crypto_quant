"""E096 — H078-S: BTC-hedged perp short after pump events, with perp prices and funding (spec: REGISTRY H078-S).

Needs E095's event file for the partition. Reproduce: python -m research.experiments.E096_pump_short_perp validation|holdout [E095|E097]  (E097 = H079b-S crash events)
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E044_listing_drift import PERP_MAP
from src.data.store import HOLD, LOG, PROC
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
COST = 0.0050
H = pd.Timedelta(hours=1)


def load(name, ho):
    parts = [pd.read_parquet(r / name) for r in ((PROC, HOLD) if ho else (PROC,)) if (r / name).exists()]
    if not parts:
        return None
    k = pd.concat(parts)
    return k[~k.index.duplicated()].sort_index()


def run(partition="validation", source="E095"):
    tag = "" if source == "E095" else f"_{source}"
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tum_*_1h + um_*_funding + spot_BTCUSDT_1h\t{'H078-S' if source == 'E095' else 'H079b-S'} final holdout test (registry)\n")
    E = pd.read_csv(ROOT / f"research/experiments/{source}_{partition}_events.csv", parse_dates=["t"])
    E = E[E.perp.astype(str) == "True"]
    btc = load("spot_BTCUSDT_1h.parquet", ho).close
    rows, dropped = [], 0
    for r in E.itertuples():
        p = PERP_MAP.get(r.sym)
        k = load(f"um_{p}_1h.parquet", ho) if p else None
        a, b = r.t + H, r.t + 73 * H                      # bars whose closes are entry and exit
        if k is None or a not in k.index or b not in k.index or a not in btc.index or b not in btc.index:
            dropped += 1
            continue
        pe, px = float(k.close[a]), float(k.close[b])
        f = load(f"um_{p}_funding.parquet", ho)
        fund = 0.0 if f is None else float(f.funding_rate[(f.index > a + H) & (f.index <= b + H)].sum())
        hedge = float(btc[b] / btc[a] - 1)
        pnl = -(px / pe - 1) + hedge + fund - COST
        rows.append(dict(t=r.t, sym=r.sym, perp=p, perp_ret=px / pe - 1, hedge=hedge, funding=fund, pnl=pnl))
    D = pd.DataFrame(rows)
    D.to_csv(ROOT / f"research/experiments/E096{tag}_{partition}_trades.csv", index=False)
    x = D.pnl
    mo = x.groupby(D.t.dt.to_period("M")).mean()
    top5 = x.sort_values(ascending=False).head(5).sum() / x.sum() if x.sum() > 0 else np.nan
    cap = x.clip(lower=-1.0)
    res = {"partition": partition, "trades": len(D), "dropped_no_perp_price": dropped, "coins": int(D.sym.nunique()),
           "mean_pct": round(float(x.mean() * 100), 2), "median_pct": round(float(x.median() * 100), 2),
           "hit": round(float((x > 0).mean()), 3), "worst_pct": round(float(x.min() * 100), 1),
           "t_trade": round(float(x.mean() / x.std(ddof=1) * np.sqrt(len(x))), 2),
           "months": len(mo), "monthly_mean_pct": round(float(mo.mean() * 100), 2), "t_monthly_gate": round(float(nw_tstat(mo.values, 2)), 2),
           "share_months_positive": round(float((mo > 0).mean()), 3), "top5_share_of_pnl": round(float(top5), 2),
           "funding_mean_pct": round(float(D.funding.mean() * 100), 3), "perp_ret_mean_pct": round(float(D.perp_ret.mean() * 100), 2),
           "capped_minus100_mean_pct": round(float(cap.mean() * 100), 2),
           "losses_worse_than_minus50pct": int((x < -0.5).sum())}
    res["by_year"] = {int(y): dict(n=len(g), mean_pct=round(float(g.mean() * 100), 2), median_pct=round(float(g.median() * 100), 2))
                      for y, g in x.groupby(D.t.dt.year)}
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E096{tag}_{partition}_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "validation", sys.argv[2] if len(sys.argv) > 2 else "E095")
