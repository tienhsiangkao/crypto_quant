"""E087 — H069: entry funding of a new listing's perp predicts the P007 short outcome (spec: REGISTRY H069).

Uses E044 discovery + validation events (no holdout). Reproduce: python -m research.experiments.E087_listing_entry_funding
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

import src  # noqa: F401
from research.experiments.E044_listing_drift import PERP_MAP
from src.data.store import PROC

ROOT = Path(__file__).resolve().parents[2]


def entry_funding(perp, a):
    f = PROC / f"um_{perp}_funding.parquet"
    if not f.exists():
        return np.nan
    fd = pd.read_parquet(f)
    r = fd.funding_rate * 8 / fd.funding_interval_hours.fillna(8)
    w = r[(r.index > a - pd.Timedelta(hours=24)) & (r.index <= a)]
    return float(w.mean() * 3 * 365) if len(w) else np.nan


def runup(spot, d0, a):
    k = pd.read_parquet(PROC / f"spot_{spot}_1h.parquet", columns=["open", "close"])
    p0 = float(k.open.iloc[0])
    pa = float(k.close.loc[:a - pd.Timedelta(hours=1)].iloc[-1])
    return np.log(pa / p0)


def run():
    rows = []
    for part in ("discovery", "validation"):
        E = pd.read_csv(ROOT / f"research/experiments/E044_{part}_events.csv")
        E = E[E.perp.astype(str) == "True"]
        for r in E.itertuples():
            d0 = pd.Timestamp(r.d0)
            a = d0 + pd.Timedelta(days=2)
            p = PERP_MAP.get(r.ticker, r.ticker)
            rows.append(dict(part=part, ticker=r.ticker, d0=str(d0.date()), short_net=r.short_net, f0=entry_funding(p, a), runup=runup(r.ticker, d0, a)))
    D = pd.DataFrame(rows)
    D.to_csv(ROOT / "research/experiments/E087_events.csv", index=False)
    W = D.dropna(subset=["f0", "short_net"])
    m = sm.OLS(W.short_net, sm.add_constant(W.f0)).fit(cov_type="HC3")
    rho, pr = stats.spearmanr(W.f0, W.short_net)
    res = {"events": len(D), "with_funding": len(W), "f0_median_ann_pct": round(float(W.f0.median() * 100), 1),
           "share_negative_f0": round(float((W.f0 < 0).mean()), 3),
           "primary": dict(slope=round(float(m.params["f0"]), 3), t_hc3=round(float(m.tvalues["f0"]), 2), spearman=round(float(rho), 3), spearman_p=round(float(pr), 3))}
    for nm, g in (("keep_f0_ge_0", W[W.f0 >= 0]), ("skip_f0_lt_0", W[W.f0 < 0])):
        res[nm] = dict(n=len(g), mean_pct=round(float(g.short_net.mean() * 100), 1), median_pct=round(float(g.short_net.median() * 100), 1),
                       worst_pct=round(float(g.short_net.min() * 100), 1), hit=round(float((g.short_net > 0).mean()), 3))
    for part, g in W.groupby("part"):
        mm = sm.OLS(g.short_net, sm.add_constant(g.f0)).fit(cov_type="HC3")
        res[part] = dict(n=len(g), slope=round(float(mm.params["f0"]), 3), t=round(float(mm.tvalues["f0"]), 2),
                         spearman=round(float(stats.spearmanr(g.f0, g.short_net)[0]), 3))
    m2 = sm.OLS(W.short_net, sm.add_constant(W[["f0", "runup"]])).fit(cov_type="HC3")
    res["with_runup"] = {c: dict(coef=round(float(m2.params[c]), 3), t=round(float(m2.tvalues[c]), 2)) for c in ("f0", "runup")}
    print(json.dumps(res, indent=1))
    (ROOT / "research/experiments/E087_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    run()
