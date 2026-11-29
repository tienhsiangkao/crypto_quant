"""E034 — H020: are decayed effects dormant (alive in a retail-leverage regime) or dead?

Regime: LEV_d = median over the original 87 perps of trailing-7-day summed funding (settlements in
(d-7d, d]) x 365/7; ON if LEV_d >= 0.15. Effects recomputed with their frozen code:
  H007  daily FM slope of 7d residual fwd return on composite (E017, original universe)      [+]
  H004  daily Q1-Q5 3-day fwd price spread on f24 quintiles (E008 rules, original top-40)    [+]
  H016  same as H004 on perp-volume ranks 41-150, all perps (>= 15 members/day)            [+]
  H002  hourly slope of y24 on multi-scale TSMOM signal, BTC/ETH/ETHBTC pooled (src.signals) [+]
Day-level effects: HAC regression stat_d = a + b*ON_d (lags 2h); ON mean = a + b.
Hourly H002: slopes on ON / OFF hours with NW t on the score (lag 48).
Reproduce: python -m research.experiments.E034_dormancy discovery
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

from research.experiments.E017_xs_mom_robustness import composite, fm_series
from src.data.panel import build_panel, universe
from src.data.store import DISCOVERY_END, HOLDOUT_START, PROC, load
from src.data.xs_panel import ORIGINAL, build
from src.signals.hourly import H002_H, H002_LS, fwd_sum, hourly_returns, sigma, window_sum
from src.statistics.core import nw_se_mean

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": (pd.Timestamp("2020-01-08", tz="UTC"), DISCOVERY_END),
       "validation": (DISCOVERY_END, HOLDOUT_START)}


def regime(include_holdout=False):
    from src.data.store import HOLD
    f7 = {}
    for p in PROC.glob("um_*_funding.parquet"):
        s = p.name.split("_")[1]
        if s not in ORIGINAL:
            continue
        f = pd.read_parquet(p).funding_rate
        if include_holdout and (HOLD / p.name).exists():
            f = pd.concat([f, pd.read_parquet(HOLD / p.name).funding_rate])
        f.index = f.index.floor("h")
        d = f.groupby(f.index.ceil("1D")).sum()
        d = d.asfreq("1D", fill_value=0.0)
        f7[s] = d.rolling(7, min_periods=7).sum()
    F = pd.DataFrame(f7)
    return F.median(axis=1) * 365 / 7


def day_effect(series, on, h):
    d = pd.concat([series.rename("y"), on.rename("on")], axis=1).dropna()
    o = sm.OLS(d.y, sm.add_constant(d.on.astype(float))).fit(cov_type="HAC", cov_kwds={"maxlags": 2 * h})
    yon, yoff = d.y[d.on.astype(bool)], d.y[~d.on.astype(bool)]
    tt = lambda x: float(x.mean() / nw_se_mean(x.values, 2 * h)) if len(x) > 10 else np.nan  # noqa: E731
    return dict(on_mean=float(yon.mean()), on_t=round(tt(yon), 2), n_on=len(yon), off_mean=float(yoff.mean()),
                off_t=round(tt(yoff), 2), n_off=len(yoff), diff=float(o.params["on"]), diff_t=round(float(o.tvalues["on"]), 2))


def quintile_spread(P_, U_, h=3):
    out = {}
    for d, g in U_.groupby("date"):
        g = g.dropna(subset=["f24", f"r_fwd_{h}"])
        if len(g) < 15:
            continue
        q = pd.qcut(g.f24.rank(method="first"), 5, labels=False)
        out[d] = g[f"r_fwd_{h}"][q.values == 0].mean() - g[f"r_fwd_{h}"][q.values == 4].mean()
    return pd.Series(out)


def h002_by_regime(on_daily, lo, hi):
    xs, ys, ons = [], [], []
    for a in ("BTCUSDT", "ETHUSDT", "ETHBTC"):
        df = load("spot", a, "1m")
        df = df[(df.index >= lo - pd.Timedelta(days=200)) & (df.index < hi)]
        r = hourly_returns(df)
        sig = sigma(r.values)
        S = np.mean([window_sum(r.values, L) / (sig * np.sqrt(L)) for L in H002_LS], axis=0)
        y = fwd_sum(r.values, H002_H) / (sig * np.sqrt(H002_H))
        keep = np.asarray((r.index >= lo) & (r.index < hi - pd.Timedelta(hours=H002_H)))
        on = on_daily.reindex(r.index.floor("1D")).values
        xs.append(S[keep]), ys.append(y[keep]), ons.append(on[keep])
    x, y, on = np.concatenate(xs), np.concatenate(ys), np.concatenate(ons)
    res = {}
    for name, m in (("on", on == 1), ("off", on == 0)):
        mm = m & np.isfinite(x) & np.isfinite(y)
        xx, yy = x[mm] - x[mm].mean(), y[mm] - y[mm].mean()
        b = float(xx @ yy / (xx @ xx))
        se = nw_se_mean(xx * (yy - b * xx), 48) * len(xx) / (xx @ xx)
        res[name] = dict(slope=round(b, 4), t=round(b / se, 2), n_hours=int(mm.sum()))
    return res


def run(partition="discovery"):
    lo, hi = WIN[partition]
    lev = regime()
    on = (lev >= 0.15).astype(int)
    on_p = on[(on.index >= lo) & (on.index < hi)]
    res = {"partition": partition, "on_days": int(on_p.sum()), "off_days": int((on_p == 0).sum()),
           "lev_median": round(float(lev[(lev.index >= lo) & (lev.index < hi)].median()), 4)}
    # H007
    X = build()
    S = composite(X["E"], X["U"])
    cs = X["E"].fillna(0.0).cumsum()
    b7 = fm_series(S, cs.shift(-7) - cs, X["U"], lo, hi - pd.Timedelta(days=8))
    res["H007"] = day_effect(b7, on, 7)
    # H004 (original top-40) and H016 (tail 41-150)
    P = build_panel(symbols="original")
    P = P[(P.date >= lo) & (P.date < hi - pd.Timedelta(days=3))]
    res["H004"] = day_effect(quintile_spread(P, universe(P)), on, 3)
    Pt = build_panel(symbols="all")
    Pt = Pt[(Pt.date >= lo) & (Pt.date < hi - pd.Timedelta(days=3))]
    res["H016"] = day_effect(quintile_spread(Pt, universe(Pt, top_n=150, rank_min=41)), on, 3)
    res["H002"] = h002_by_regime(on, lo, hi)
    print(json.dumps(res, indent=1, default=float))
    (ROOT / f"research/experiments/E034_{partition}_results.json").write_text(json.dumps(res, indent=1, default=float))
    lev.to_frame("lev").to_csv(ROOT / "research/experiments/E034_regime_series.csv")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
