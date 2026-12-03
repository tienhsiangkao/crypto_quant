"""E118 — H105: capacity of the Upbit 5-day giveback short (P016) from Binance bookDepth (spec: REGISTRY H105). Validation only.

Reproduce: python -m research.experiments.E118_upbit_short_capacity
"""
import datetime as dt
import json
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E077_listing_short_capacity import GRID, curve, slippage

ROOT = Path(__file__).resolve().parents[2]
FEES = 0.003


def run():
    pm = json.loads((ROOT / "data/manifests/spot_perp_map_2026-11-29.json").read_text(encoding="utf-8"))["spot_to_perp"]
    E = pd.read_csv(ROOT / "research/experiments/E112_validation_events.csv")
    E = E[E.short5_net.notna()].copy()
    rows = []
    for r in E.itertuples():
        d0 = pd.Timestamp(r.d0).date()
        p = pm.get(r.sym, r.sym)
        a, b = (d0 + dt.timedelta(days=1)).isoformat(), (d0 + dt.timedelta(days=6)).isoformat()
        cb, ca = curve(p, a, -1), curve(p, b, +1)
        row = dict(ticker=r.sym, perp=p, d0=str(d0), edge=-r.car5, bid1=None if cb is None else cb[1], ask1=None if ca is None else ca[1])
        for Q in GRID:
            row[f"slip_{int(Q)}"] = (slippage(cb, Q) + slippage(ca, Q)) if cb is not None and ca is not None else np.nan
        rows.append(row)
    D = pd.DataFrame(rows)
    D.to_csv(ROOT / "research/experiments/E118_validation_events.csv", index=False)
    ok = D.bid1.notna() & D.ask1.notna()
    res = {"events": len(D), "with_depth_both_days": int(ok.sum()),
           "median_bid1pct_entry_usd": round(float(D.bid1.median()), 0), "p10_bid1pct_entry_usd": round(float(D.bid1.quantile(0.1)), 0),
           "median_ask1pct_exit_usd": round(float(D.ask1.median()), 0),
           "edge_mean_pct_before_costs": round(float(D.loc[ok, "edge"].mean() * 100), 2),
           "edge_median_pct_before_costs": round(float(D.loc[ok, "edge"].median() * 100), 2), "grid": {}}
    cap = None
    for Q in GRID:
        s = D.loc[ok, f"slip_{int(Q)}"]
        net = D.loc[ok, "edge"] - FEES - s
        g = dict(feasible_share=round(float(s.notna().mean()), 3), slip_mean_bp=round(float(s.mean() * 1e4), 1),
                 slip_median_bp=round(float(s.median() * 1e4), 1), net_mean_pct=round(float(net.mean() * 100), 2),
                 net_median_pct=round(float(net.median() * 100), 2), usd_pnl_mean_per_event=round(float(net.mean() * Q), 0))
        res["grid"][f"{int(Q):,}"] = g
        if g["feasible_share"] >= 0.9 and g["slip_mean_bp"] <= 100:
            cap = Q
    res["practical_capacity_usd_per_event"] = cap
    print(json.dumps(res, indent=1))
    (ROOT / "research/experiments/E118_validation_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    run()
