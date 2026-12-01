"""E080 — H062: cost of harvesting BTC's variance premium from Binance option quotes (spec: REGISTRY H062).

Reproduce: python -m research.experiments.E080_vrp_costs
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from src.data.binance_archive import RAW

ROOT = Path(__file__).resolve().parents[2]
FEE = 3e-4
HEDGE = 5e-4


def day_stats(f):
    D = pd.read_csv(f, dtype={"hour": str, "strike": str})
    if D.empty:
        return None
    D = D[D.hour.astype(int) == D.hour.astype(int).min()].copy()     # hour 00, or the first hour present
    d = pd.Timestamp(D.date.iloc[0])
    D["expiry"] = pd.to_datetime(D.symbol.str.split("-").str[1], format="%y%m%d") + pd.Timedelta(hours=8)
    D["dte"] = (D.expiry - d).dt.total_seconds() / 86400
    for c in ("best_bid_price", "best_ask_price", "vega", "delta", "gamma", "mark_price", "mark_iv"):
        D[c] = pd.to_numeric(D[c], errors="coerce")
    D["K"] = D.symbol.str.split("-").str[2].astype(float)
    sel = D[(D.dte >= 20) & (D.dte <= 40) & (D.delta.abs() >= 0.4) & (D.delta.abs() <= 0.6) &
            (D.best_bid_price > 0) & (D.best_ask_price > 0) & (D.vega > 0)].copy()
    if sel.empty:
        return None
    # index level: put-call parity is unnecessary; use strike of the delta~0.5 call as an ATM proxy for S
    S = float(np.median(sel.K))
    sel["half_spread_vp"] = (sel.best_ask_price - sel.best_bid_price) / 2 / sel.vega
    sel["fee_usd"] = np.minimum(FEE * S, 0.10 * sel.mark_price)
    sel["fee_vp"] = sel.fee_usd / sel.vega
    sel["spread_share"] = (sel.best_ask_price - sel.best_bid_price) / sel.mark_price
    iv = float(sel.mark_iv.median())
    gamma = float(sel.gamma.median())             # per option; straddle = 2 x
    vega = float(sel.vega.median())
    sd_daily = S * iv / np.sqrt(365)
    hedge_usd = HEDGE * S * (2 * gamma) * sd_daily * 0.8 * 30   # 30 daily rebalances, |delta change| x notional x cost
    return dict(date=str(d.date()), S=S, n=len(sel), iv=iv, half_spread_vp=float(sel.half_spread_vp.median()),
                fee_vp=float(sel.fee_vp.median()), spread_share=float(sel.spread_share.median()),
                hedge_vp=hedge_usd / (2 * vega))


def run(sym="BTCUSDT"):
    files = sorted((RAW / f"option/daily/EOHSummary/{sym}").glob("*.zip"))
    rows = [r for f in files if (r := day_stats(f)) is not None]
    D = pd.DataFrame(rows)
    D.to_csv(ROOT / ("research/experiments/E080_daily" + ("" if sym == "BTCUSDT" else "_" + sym) + ".csv"), index=False)
    D["entry_vp"] = D.half_spread_vp + D.fee_vp
    D["total_vp"] = D.entry_vp + D.hedge_vp

    def q(c):
        return dict(median=round(float(D[c].median()), 2), p25=round(float(D[c].quantile(0.25)), 2), p75=round(float(D[c].quantile(0.75)), 2))
    res = {"days": len(D), "first": D.date.iloc[0], "last": D.date.iloc[-1], "options_per_day": round(float(D.n.mean()), 1),
           "atm_iv_median_pct": round(float(D.iv.median() * 100), 1),
           "half_spread_vol_pts": q("half_spread_vp"), "fee_vol_pts": q("fee_vp"), "entry_cost_vol_pts": q("entry_vp"),
           "hedge_cost_vol_pts": q("hedge_vp"), "total_cost_vol_pts": q("total_vp"),
           "spread_share_of_premium_median": round(float(D.spread_share.median()), 3)}
    tot = res["total_cost_vol_pts"]["median"]
    res["net_premium_vol_pts"] = dict(validation=round(8.4 - tot, 2), holdout=round(5.5 - tot, 2))
    res["classification"] = "costs absorb most of the premium" if tot >= 4.2 else "premium survives costs at retail taker rates"
    print(json.dumps(res, indent=1))
    (ROOT / ("research/experiments/E080_results" + ("" if sym == "BTCUSDT" else "_" + sym) + ".json")).write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    import sys
    run(sys.argv[1] if len(sys.argv) > 1 else "BTCUSDT")
