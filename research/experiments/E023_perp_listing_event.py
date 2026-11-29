"""E023 — Perp-listing event study (H010 candidate): does removing the short-sale constraint correct
overpricing?

Event: first USD-M perp kline for a coin that already had >= 60 days of Binance spot trading.
Day 0 = UTC day of the first perp bar. Spot daily closes at 00:00 UTC (xs_panel prices).
Abnormal returns (log): (i) BTC-residual with beta from days [-90,-31]; (ii) minus the equal-weight
mean return of the spot universe (volume ranks 1-200, ex event coin) — neutralizes alt seasons.
Windows: CAR[-30,-1] run-up, [-3,-1] announcement, [+1,+7], [+1,+30] post (shortable from +1).
Inference: event-level means with standard errors clustered by calendar month of day 0.
Tradable leg: short the new perp at 01:00 UTC of day +1, cover at 01:00 of day +8 (and +31);
funding actual; costs 30 bp/side; reported per event in bp.
Partition by day 0: discovery < 2022-12-01 (so +30 stays inside), validation 2023-01..2024-11,
holdout 2025-01..2026-09.
Reproduce: python -m research.experiments.E023_perp_listing_event discovery
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from research.experiments.E021_tail_fade_strategy import MAP
from src.data.store import HOLD, LOG, PROC
from src.data.xs_panel import build

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2019-01-01", "2022-12-01"), "validation": ("2023-01-01", "2024-12-01"),
       "holdout": ("2025-01-01", "2026-10-01")}
COST = 30.0


def clustered_t(x, groups):
    x = pd.Series(np.asarray(x, float))
    g = pd.Series(np.asarray(groups))
    m = x.notna()
    x, g = x[m], g[m]
    if len(x) < 5:
        return np.nan, np.nan
    u = x - x.mean()
    cs = u.groupby(g.values).sum()
    se = np.sqrt((cs ** 2).sum()) / len(x)
    return float(x.mean()), float(x.mean() / se)


def run(partition="discovery"):
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_1h_all+um_1h_tail+funding\tH010 final holdout test (registry)\n")
    X = build(top_n=200, rank_min=1, symbols="all", include_holdout=ho)
    P, R, beta = X["P"], X["R"], X["beta"]
    U = X["U"]
    mkt = R.where(U).mean(axis=1)  # equal-weight top-200 universe return
    rb = R["BTCUSDT"]
    lo, hi = (pd.Timestamp(x, tz="UTC") for x in WIN[partition])
    rows = []
    for c, p in MAP.items():
        f = PROC / f"um_{p}_1h.parquet"
        fr = PROC / f"um_{p}_funding.parquet"
        if c not in R.columns:
            continue
        # perps first listed inside the holdout exist only under data/holdout (fix 2026-11-29)
        parts_k = [pd.read_parquet(f)] if f.exists() else []
        parts_f = [pd.read_parquet(fr).funding_rate] if fr.exists() else []
        if ho:
            if (HOLD / f.name).exists():
                parts_k.append(pd.read_parquet(HOLD / f.name))
            if (HOLD / fr.name).exists():
                parts_f.append(pd.read_parquet(HOLD / fr.name).funding_rate)
        if not parts_k:
            continue
        k = pd.concat(parts_k)
        fu = pd.concat(parts_f) if parts_f else pd.Series(dtype=float)
        d0 = k.index[0].floor("1D")
        if not (lo <= d0 < hi):
            continue
        r = R[c]
        first_spot = r.first_valid_index()
        if first_spot is None or (d0 - first_spot).days < 60:
            continue
        i0 = R.index.get_loc(d0)
        if i0 + 31 >= len(R):
            continue
        pre = slice(i0 - 90, i0 - 30)
        rr, bb = r.iloc[pre], rb.iloc[pre]
        ok = rr.notna() & bb.notna()
        b = float(np.cov(rr[ok], bb[ok])[0, 1] / bb[ok].var()) if ok.sum() > 30 else 1.0
        ab_btc = r - b * rb
        ab_mkt = r - mkt

        def car(a, s, e):
            seg = a.iloc[i0 + s: i0 + e + 1]
            return float(seg.sum()) if seg.notna().sum() >= 0.8 * (e - s + 1) else np.nan

        # tradable short on the new perp: 01:00 of day+1 -> 01:00 of day+8 / +31
        c1 = k.close.copy()
        c1.index = c1.index + pd.Timedelta(hours=1)
        c1 = c1[c1.index.hour == 1]
        c1.index = c1.index.floor("1D")
        fu.index = fu.index.floor("h")
        trade = {}
        for h in (7, 30):
            e, x = d0 + pd.Timedelta(days=1), d0 + pd.Timedelta(days=1 + h)
            if e in c1.index and x in c1.index:
                gross = -np.log(c1[x] / c1[e]) * 1e4
                fsum = fu[(fu.index > e + pd.Timedelta(hours=1)) & (fu.index <= x + pd.Timedelta(hours=1))].sum() * 1e4
                bt = float(rb.iloc[i0 + 1: i0 + 1 + h].sum())
                trade[h] = dict(gross=gross, funding=fsum, net=gross + fsum - 2 * COST, net_btc_hedged=gross + fsum - 2 * COST + b * bt * 1e4)
        rows.append(dict(coin=c, perp=p, d0=d0, month=d0.strftime("%Y-%m"), beta=b,
                         runup_btc=car(ab_btc, -30, -1), runup_mkt=car(ab_mkt, -30, -1),
                         ann_btc=car(ab_btc, -3, -1), ann_mkt=car(ab_mkt, -3, -1),
                         d0_mkt=car(ab_mkt, 0, 0),
                         post7_btc=car(ab_btc, 1, 7), post7_mkt=car(ab_mkt, 1, 7),
                         post30_btc=car(ab_btc, 1, 30), post30_mkt=car(ab_mkt, 1, 30),
                         **{f"short{h}_{k2}": v for h, d in trade.items() for k2, v in d.items()}))
    D = pd.DataFrame(rows)
    D.to_csv(ROOT / f"research/experiments/E023_{partition}_events.csv", index=False)
    res = {"partition": partition, "n_events": len(D)}
    for col in ["runup_btc", "runup_mkt", "ann_btc", "ann_mkt", "d0_mkt", "post7_btc", "post7_mkt", "post30_btc", "post30_mkt"]:
        m, t = clustered_t(D[col] * 1e4, D.month)
        res[col] = dict(mean_bp=round(m, 1), t=round(t, 2), median_bp=round(float(D[col].median() * 1e4), 1))
    for col in [c for c in D.columns if c.startswith("short")]:
        m, t = clustered_t(D[col], D.month)
        res[col] = dict(mean_bp=round(m, 1), t=round(t, 2), median_bp=round(float(D[col].median()), 1),
                        hit=round(float((D[col] > 0).mean()), 3), n=int(D[col].notna().sum()))
    # conditional on run-up tercile (market-adjusted)
    D["runup_terc"] = pd.qcut(D.runup_mkt.rank(method="first"), 3, labels=["low", "mid", "high"])
    res["post30_mkt_by_runup"] = {str(k): dict(zip(("mean_bp", "t"), (round(v, 1) for v in clustered_t(g.post30_mkt * 1e4, g.month)))) | {"n": len(g)}
                                  for k, g in D.groupby("runup_terc", observed=True)}
    res["short30_net_by_runup"] = {str(k): dict(zip(("mean_bp", "t"), (round(v, 1) for v in clustered_t(g.short30_net, g.month)))) | {"n": int(g.short30_net.notna().sum())}
                                   for k, g in D.groupby("runup_terc", observed=True) if "short30_net" in g}
    res["by_year_post30_mkt_bp"] = {int(y): round(float(g.post30_mkt.mean() * 1e4), 1) for y, g in D.groupby(D.d0.dt.year)}
    print(json.dumps(res, indent=1, default=float))
    (ROOT / f"research/experiments/E023_{partition}_results.json").write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
