"""E077 — H059: capacity of the new-listing perp short (P007) from Binance bookDepth (spec: REGISTRY H059).

Validation events only (E044, perp available). Reproduce: python -m research.experiments.E077_listing_short_capacity
"""
import datetime as dt
import json
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from src.data.binance_archive import RAW

ROOT = Path(__file__).resolve().parents[2]
GRID = [10e3, 25e3, 50e3, 100e3, 250e3, 500e3, 1e6]
PCT = np.array([0, 1, 2, 3, 4, 5], dtype=float) / 100


def depth_file(sym, day):
    return RAW / f"futures/um/daily/bookDepth/{sym}/{sym}-bookDepth-{day}.zip"


def curve(sym, day, side):
    """Median over first-hour snapshots of cumulative notional at 1..5% on one side (side=-1 bids, +1 asks)."""
    f = depth_file(sym, day)
    if not f.exists():
        return None
    D = pd.read_csv(f)
    D["timestamp"] = pd.to_datetime(D["timestamp"])
    D = D[D.timestamp < D.timestamp.dt.floor("1D").min() + pd.Timedelta(hours=1)]
    D = D[np.sign(D.percentage) == side]
    if D.empty:
        return None
    m = D.assign(k=D.percentage.abs()).groupby("k").notional.median()
    if not all(k in m.index for k in (1, 2, 3, 4, 5)):
        return None
    return np.r_[0.0, m.loc[[1, 2, 3, 4, 5]].to_numpy()]


def slippage(c, Q):
    """Average execution slippage (fraction) of a market order of notional Q sweeping a linear-interpolated book."""
    c = np.maximum.accumulate(c)
    if Q > c[-1]:
        return np.nan
    xs = float(np.interp(Q, c, PCT))
    grid = np.linspace(0, xs, 201)
    integ = np.trapezoid(np.interp(grid, PCT, c), grid)
    return xs - integ / Q


def run():
    pm = json.loads((ROOT / "data/manifests/spot_perp_map_2026-11-29.json").read_text(encoding="utf-8"))["spot_to_perp"]
    E = pd.read_csv(ROOT / "research/experiments/E044_validation_events.csv")
    E = E[E.perp.astype(str) == "True"].copy()
    rows = []
    for r in E.itertuples():
        d0 = pd.Timestamp(r.d0).date()
        p = pm.get(r.ticker, r.ticker)
        a, b = (d0 + dt.timedelta(days=2)).isoformat(), (d0 + dt.timedelta(days=62)).isoformat()
        cb, ca = curve(p, a, -1), curve(p, b, +1)
        row = dict(ticker=r.ticker, perp=p, d0=str(d0), short_net=r.short_net,
                   bid1_entry=None if cb is None else cb[1], bid5_entry=None if cb is None else cb[5],
                   ask1_exit=None if ca is None else ca[1], ask5_exit=None if ca is None else ca[5])
        for Q in GRID:
            row[f"slip_{int(Q)}"] = (slippage(cb, Q) + slippage(ca, Q)) if cb is not None and ca is not None else np.nan
        rows.append(row)
    D = pd.DataFrame(rows)
    D.to_csv(ROOT / "research/experiments/E077_validation_events.csv", index=False)
    ok = D.bid1_entry.notna() & D.ask1_exit.notna()
    res = {"events": len(D), "with_depth_both_days": int(ok.sum()),
           "median_bid1pct_entry_usd": round(float(D.bid1_entry.median()), 0),
           "median_bid5pct_entry_usd": round(float(D.bid5_entry.median()), 0),
           "median_ask1pct_exit_usd": round(float(D.ask1_exit.median()), 0),
           "p10_bid1pct_entry_usd": round(float(D.bid1_entry.quantile(0.1)), 0),
           "short_net_mean_pct_no_impact": round(float(D.loc[ok, "short_net"].mean() * 100), 2),
           "short_net_median_pct_no_impact": round(float(D.loc[ok, "short_net"].median() * 100), 2), "grid": {}}
    cap = None
    for Q in GRID:
        s = D.loc[ok, f"slip_{int(Q)}"]
        feas = s.notna()
        net = D.loc[ok, "short_net"] - s
        g = dict(feasible_share=round(float(feas.mean()), 3),
                 slip_mean_bp=round(float(s.mean() * 1e4), 1) if feas.any() else None,
                 slip_median_bp=round(float(s.median() * 1e4), 1) if feas.any() else None,
                 net_mean_pct=round(float(net.mean() * 100), 2) if feas.any() else None,
                 net_median_pct=round(float(net.median() * 100), 2) if feas.any() else None,
                 usd_pnl_mean_per_event=round(float(net.mean() * Q), 0) if feas.any() else None)
        res["grid"][f"{int(Q):,}"] = g
        if g["feasible_share"] >= 0.9 and g["slip_mean_bp"] is not None and g["slip_mean_bp"] <= 100:
            cap = Q
    res["practical_capacity_usd_per_event"] = cap
    print(json.dumps(res, indent=1))
    (ROOT / "research/experiments/E077_validation_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    run()
