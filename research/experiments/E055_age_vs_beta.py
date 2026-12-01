"""E055 — H041b: age factor controlling for market beta (spec: REGISTRY H041b). discovery|validation only."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E044_listing_drift import first_day
from research.experiments.E048_price_and_illiquidity import fm
from src.data.xs_panel import build
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2019-07-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01")}


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    X = build(top_n=200, rank_min=1, symbols="all")
    R, U = X["R"], X["U"]
    mkt = R.where(U).mean(axis=1)
    AB = R.sub(mkt, axis=0)
    first = {s: first_day("spot", s, False) for s in R.columns}
    months = pd.date_range(lo, hi, freq="MS", tz="UTC")
    rows = []
    for d, nxt in zip(months[:-1], months[1:]):
        seg = AB.loc[(AB.index > d) & (AB.index <= nxt)]
        past = R.loc[(R.index > d - pd.Timedelta(days=180)) & (R.index <= d)]
        m = mkt.loc[past.index]
        mret = float(mkt.loc[(mkt.index > d) & (mkt.index <= nxt)].sum())
        for t in U.columns[U.loc[d]]:
            if first.get(t) is None or seg[t].notna().mean() < 0.8:
                continue
            y = past[t]
            ok = y.notna() & m.notna()
            if ok.sum() < 120:
                continue
            b = np.cov(y[ok], m[ok])[0, 1] / np.var(m[ok], ddof=1)
            rows.append(dict(month=d, ret=float(seg[t].sum()), logage=float(np.log(max((d - first[t]).days, 1))),
                             beta=0.6 * b + 0.4, mret=mret))
    D = pd.DataFrame(rows)
    res = {"partition": partition, "months": int(D.month.nunique())}
    two = fm(D, ["logage", "beta"])
    one = fm(D, ["logage"])["logage"]
    res["age_alone"] = dict(mean_pct=round(float(one.mean() * 100), 2), t=round(float(nw_tstat(one.values, 3)), 2))
    res["age_controlling_beta"] = dict(mean_pct=round(float(two.logage.mean() * 100), 2), t=round(float(nw_tstat(two.logage.values, 3)), 2))
    res["beta_controlling_age"] = dict(mean_pct=round(float(two.beta.mean() * 100), 2), t=round(float(nw_tstat(two.beta.values, 3)), 2))
    up = D.groupby("month").mret.first() > 0
    res["age_up_months"] = round(float(one[up.reindex(one.index)].mean() * 100), 2)
    res["age_down_months"] = round(float(one[~up.reindex(one.index)].mean() * 100), 2)
    res["n_up_down"] = [int(up.reindex(one.index).sum()), int((~up.reindex(one.index)).sum())]
    res["corr_age_beta_mean"] = round(float(D.groupby("month").apply(lambda g: g.logage.corr(g.beta)).mean()), 3)
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E055_{partition}_results.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
