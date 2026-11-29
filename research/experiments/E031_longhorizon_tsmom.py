"""E031 — H017: long-horizon time-series trend across the top-50 coins (monthly rebalance).

Spec = REGISTRY H017 (commit cfd970e). Signal s = mean sign(log return over L), L in {30,90,180,365}d.
Primary long/flat w = max(s,0)*(0.40/sigma)/N; benchmark always-long w = (0.40/sigma)/N; secondary
long/short w = s*(0.40/sigma)/N; BTC-only 200d-MA long/flat (descriptive). Rebalance first day of each
month using that day's 00:00 signal, executed at the next day's 00:00 price. Costs 15 bp/side.
Statistic: alpha of monthly strategy returns on monthly benchmark returns (HAC lag 3), Sharpe, maxDD.
Reproduce: python -m research.experiments.E031_longhorizon_tsmom discovery
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

from src.data.store import DISCOVERY_END, HOLDOUT_START
from src.data.xs_panel import build

ROOT = Path(__file__).resolve().parents[2]
LS = (30, 90, 180, 365)
COST = 15.0


def stats(m):
    m = m.dropna()
    eq = (1 + m).cumprod()
    return dict(ann_ret=round(float((1 + m).prod() ** (12 / len(m)) - 1), 4), ann_vol=round(float(m.std() * np.sqrt(12)), 4),
                sharpe=round(float(m.mean() / m.std() * np.sqrt(12)), 3), maxdd=round(float((eq / eq.cummax() - 1).min()), 4), n_months=len(m))


def run(partition="discovery"):
    X = build(top_n=50, rank_min=1, symbols="all")
    P, R, U = X["P"], X["R"], X["U"]
    lp = np.log(P)
    hist_ok = R.rolling(365, min_periods=330).count() >= 330
    sig = sum(np.sign(lp - lp.shift(L)) for L in LS) / len(LS)
    vol = R.rolling(60, min_periods=40).std() * np.sqrt(365)
    elig = U & hist_ok & sig.notna() & vol.notna() & (vol > 0)
    ret = P.pct_change(fill_method=None).fillna(0.0)
    days = P.index
    reb = [d for d in days if d.day == 1 and d >= pd.Timestamp("2018-06-01", tz="UTC")]

    def weights(kind):
        W = pd.DataFrame(0.0, index=days, columns=P.columns)
        for i, d in enumerate(reb):
            e = elig.loc[d]
            n = int(e.sum())
            if n == 0:
                continue
            base = (0.40 / vol.loc[d]).where(e, 0.0) / n
            if kind == "long_flat":
                w = base * sig.loc[d].clip(lower=0).where(e, 0.0)
            elif kind == "long_short":
                w = base * sig.loc[d].where(e, 0.0)
            else:  # benchmark
                w = base
            start = d + pd.Timedelta(days=1)                      # execute at next day's price
            end = reb[i + 1] + pd.Timedelta(days=1) if i + 1 < len(reb) else days[-1] + pd.Timedelta(days=1)
            W.loc[(W.index >= start) & (W.index < end)] = w.fillna(0.0).values
        return W

    def pnl(W):
        Wh = W.shift(1).fillna(0.0)                                  # weight held over (t-1, t]
        gross = (Wh * ret).sum(axis=1)
        cost = W.diff().abs().sum(axis=1).fillna(0.0) * COST / 1e4
        return gross - cost, W.abs().sum(axis=1)

    lo, hi = {"discovery": (pd.Timestamp("2019-01-01", tz="UTC"), DISCOVERY_END),
              "validation": (DISCOVERY_END, HOLDOUT_START)}[partition]
    res = {"partition": partition}
    monthly = {}
    for kind in ("long_flat", "long_short", "benchmark"):
        W = weights(kind)
        d, gross_exp = pnl(W)
        d = d[(d.index >= lo) & (d.index < hi)]
        m = (1 + d).groupby(d.index.to_period("M")).prod() - 1
        monthly[kind] = m
        res[kind] = stats(m) | {"avg_gross_exposure": round(float(gross_exp[(gross_exp.index >= lo) & (gross_exp.index < hi)].mean()), 3)}
    for kind in ("long_flat", "long_short"):
        y, x = monthly[kind], monthly["benchmark"]
        o = sm.OLS(y.values, sm.add_constant(x.values)).fit(cov_type="HAC", cov_kwds={"maxlags": 3})
        res[kind]["alpha_ann"] = round(float(o.params[0] * 12), 4)
        res[kind]["alpha_t"] = round(float(o.tvalues[0]), 2)
        res[kind]["beta_to_bench"] = round(float(o.params[1]), 3)
        res[kind]["by_year_ret"] = {int(k): round(float(v), 3) for k, v in ((1 + y).groupby(y.index.year).prod() - 1).items()}
    res["benchmark"]["by_year_ret"] = {int(k): round(float(v), 3) for k, v in ((1 + monthly["benchmark"]).groupby(monthly["benchmark"].index.year).prod() - 1).items()}
    res["avg_universe_n"] = round(float(elig.loc[reb].sum(axis=1)[(pd.DatetimeIndex(reb) >= lo) & (pd.DatetimeIndex(reb) < hi)].mean()), 1)
    # BTC-only 200d MA long/flat vs buy-and-hold (descriptive), daily signal at 00:00, trade next day
    b = P["BTCUSDT"]
    on = (b > b.rolling(200).mean()).astype(float).shift(1)
    rb = b.pct_change(fill_method=None).fillna(0.0)
    sw = on.shift(1).fillna(0.0) * rb - on.diff().abs().fillna(0.0) * 5.5 / 1e4
    for name, s in (("btc_200dma_long_flat", sw), ("btc_buy_hold", rb)):
        s = s[(s.index >= lo) & (s.index < hi)]
        res[name] = stats((1 + s).groupby(s.index.to_period("M")).prod() - 1)
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E031_{partition}_results.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
