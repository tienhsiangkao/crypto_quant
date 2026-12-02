"""E105 — H092: pump-short entry delay x holding period, selected on discovery, tested once on validation (spec: REGISTRY H092).

Reproduce: python -m research.experiments.E105_pump_short_timing discovery   (grid + selection)
           python -m research.experiments.E105_pump_short_timing validation  (selected cell only)
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E044_listing_drift import PERP_MAP
from research.experiments.E096_pump_short_perp import COST, H, load
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
EXP = ROOT / "research/experiments"
GRID = [(e, L) for e in (1, 6, 24) for L in (24, 72)]


def trades(E, e, L):
    btc = load("spot_BTCUSDT_1h.parquet", False).close
    out = []
    for r in E.itertuples():
        p = PERP_MAP.get(r.sym)
        k = load(f"um_{p}_1h.parquet", False) if p else None
        a, b = r.t + e * H, r.t + (e + L) * H             # bars whose closes are entry and exit
        if k is None or a not in k.index or b not in k.index or a not in btc.index or b not in btc.index:
            continue
        f = load(f"um_{p}_funding.parquet", False)
        fund = 0.0 if f is None else float(f.funding_rate[(f.index > a + H) & (f.index <= b + H)].sum())
        pnl = -(float(k.close[b]) / float(k.close[a]) - 1) + float(btc[b] / btc[a] - 1) + fund - COST
        out.append(dict(t=r.t, sym=r.sym, pnl=pnl, funding=fund))
    return pd.DataFrame(out)


def summary(D):
    x = D.pnl
    mo = x.groupby(D.t.dt.tz_localize(None).dt.to_period("M")).mean()
    return dict(trades=len(D), mean_pct=round(float(x.mean() * 100), 2), median_pct=round(float(x.median() * 100), 2),
                hit=round(float((x > 0).mean()), 3), worst_pct=round(float(x.min() * 100), 1), funding_pct=round(float(D.funding.mean() * 100), 3),
                months=len(mo), monthly_mean_pct=round(float(mo.mean() * 100), 2), t_monthly=round(float(nw_tstat(mo.values, 2)), 2))


def run(partition="discovery"):
    E = pd.read_csv(EXP / f"E095_{partition}_events.csv", parse_dates=["t"])
    E = E[E.perp.astype(str) == "True"]
    if partition == "discovery":
        res = {"partition": partition, "grid": {}}
        for e, L in GRID:
            res["grid"][f"delay{e}_hold{L}"] = summary(trades(E, e, L))
        ok = {k: v for k, v in res["grid"].items() if v["mean_pct"] > 0}
        best = max(ok, key=lambda k: (ok[k]["t_monthly"], -int(k.split("_")[0][5:]))) if ok else None
        res["selected"] = best
        (EXP / "E105_selected.json").write_text(json.dumps({"selected": best}), encoding="utf-8")
    else:
        sel = json.loads((EXP / "E105_selected.json").read_text(encoding="utf-8"))["selected"]
        e, L = int(sel.split("_")[0][5:]), int(sel.split("_")[1][4:])
        D = trades(E, e, L)
        D.to_csv(EXP / "E105_validation_trades.csv", index=False)
        res = {"partition": partition, "selected": sel, **summary(D)}
        res["pass"] = bool(res["mean_pct"] > 0 and res["t_monthly"] >= 2.0)
    print(json.dumps(res, indent=1))
    (EXP / f"E105_{partition}_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
