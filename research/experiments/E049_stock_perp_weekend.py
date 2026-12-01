"""E049 — H036: weekend moves of US-stock perps reverse on Monday's session (spec: REGISTRY H036).
Single final test on holdout-era data (stock perps start 2026-01).

Reproduce: python -m research.experiments.E049_stock_perp_weekend holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

import src  # noqa: F401
from src.data.store import HOLD, LOG

ROOT = Path(__file__).resolve().parents[2]
SYMS = json.loads((ROOT / "data/manifests/um_perps_2026-12-01.json").read_text())["us_equity_etf_perps"]
HOLIDAYS = {pd.Timestamp(d).date() for d in ("2026-01-19", "2026-02-16", "2026-04-03", "2026-05-25", "2026-07-03", "2026-09-07")}
COST = 5e-4
NY = "America/New_York"


def at(c, local_dt):
    """close of the 1h bar ending at local_dt (NY)."""
    t = pd.Timestamp(local_dt, tz=NY).tz_convert("UTC")
    return c.get(t, np.nan)


def run(partition="holdout"):
    assert partition == "holdout"
    with LOG.open("a") as fh:
        fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tum US-equity perps 1h (142)\tH036 single final test (registry)\n")
    rows = []
    for s in SYMS:
        f = HOLD / f"um_{s}_1h.parquet"
        if not f.exists():
            continue
        k = pd.read_parquet(f, columns=["close"])
        c = k.close.copy()
        c.index = c.index + pd.Timedelta(hours=1)        # close at bar end
        c = c[~c.index.duplicated()]
        first = c.index[0]
        for fri in pd.date_range("2026-01-02", "2026-10-30", freq="W-FRI"):
            mon = fri + pd.Timedelta(days=3)
            if fri.date() in HOLIDAYS or mon.date() in HOLIDAYS:
                continue
            if pd.Timestamp(fri, tz=NY).tz_convert("UTC") - first < pd.Timedelta(days=14):
                continue
            p_fri = at(c, f"{fri.date()} 16:00")
            p_m9 = at(c, f"{mon.date()} 09:00")
            p_m16 = at(c, f"{mon.date()} 16:00")
            if not np.all(np.isfinite([p_fri, p_m9, p_m16])):
                continue
            rows.append(dict(sym=s, weekend=str(fri.date()), W=np.log(p_m9 / p_fri), M=np.log(p_m16 / p_m9)))
    D = pd.DataFrame(rows)
    D.to_csv(ROOT / "research/experiments/E049_holdout_obs.csv", index=False)
    g = D.groupby("weekend")
    res = {"partition": partition, "obs": len(D), "weekends": int(D.weekend.nunique()), "symbols": int(D.sym.nunique())}

    def ols(y, x, groups):
        m = sm.OLS(y, sm.add_constant(x)).fit(cov_type="cluster", cov_kwds={"groups": pd.factorize(groups)[0]})
        return round(float(m.params.iloc[1]), 4), round(float(m.tvalues.iloc[1]), 2)

    res["primary_pooled_slope"], res["primary_t"] = ols(D.M.values, D.W.values, D.weekend.values)
    Wd, Md = D.W - g.W.transform("mean"), D.M - g.M.transform("mean")
    res["xs_slope"], res["xs_t"] = ols(Md.values, Wd.values, D.weekend.values)
    gm = g[["W", "M"]].mean()
    mm = sm.OLS(gm.M.values, sm.add_constant(gm.W.values)).fit(cov_type="HC1")
    res["market_component"] = dict(slope=round(float(mm.params[1]), 4), t=round(float(mm.tvalues[1]), 2), n=len(gm))
    # economics: short top-third W, long bottom-third, Monday 09:00 -> 16:00 NY
    pnl = []
    for wk, x in g:
        if len(x) < 9:
            continue
        q = x.W.rank(pct=True)
        pnl.append(x.M[q <= 1 / 3].mean() - x.M[q > 2 / 3].mean() - 4 * COST)  # 2 legs x 2 sides
    pnl = np.array(pnl)
    res["fade_book"] = dict(weekends=len(pnl), mean_bp=round(float(pnl.mean() * 1e4), 1),
                            t=round(float(pnl.mean() / pnl.std(ddof=1) * np.sqrt(len(pnl))), 2), hit=round(float((pnl > 0).mean()), 3))
    res["mean_abs_W_bp"] = round(float(D.W.abs().mean() * 1e4), 1)
    print(json.dumps(res, indent=1))
    (ROOT / "research/experiments/E049_holdout_results.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "holdout")
