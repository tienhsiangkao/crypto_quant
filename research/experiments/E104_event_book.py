"""E104 — H090 pump reversal by coin age; H091 combined event-short book (validation design) (spec: REGISTRY H090, H091).

Reproduce: python -m research.experiments.E104_event_book
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E095_pump_reversal import daystat
from src.data.store import PROC
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
EXP = ROOT / "research/experiments"


def first_bar(sym, cache={}):
    if sym not in cache:
        cache[sym] = pd.read_parquet(PROC / f"spot_{sym}_1h.parquet", columns=["close"]).close.first_valid_index()
    return cache[sym]


def h090():
    out = {}
    for part in ("discovery", "validation"):
        E = pd.read_csv(EXP / f"E095_{part}_events.csv", parse_dates=["t"])
        E["age_days"] = [(r.t - first_bar(r.sym)) / pd.Timedelta(days=1) for r in E.itertuples()]
        b = pd.cut(E.age_days, [0, 62, 365, np.inf], labels=["le62", "62to365", "gt365"])
        out[part] = {"share_by_age": {k: round(float(v), 3) for k, v in b.value_counts(normalize=True).items()},
                     **{k: daystat(E[b == k], "car72") for k in ("gt365", "62to365", "le62")}}
    d, v = out["discovery"]["gt365"], out["validation"]["gt365"]
    out["primary_pass"] = bool(d["mean_pct"] < 0 and d["t_daily"] <= -2.0 and v["mean_pct"] < 0 and v["t_daily"] <= -1.65)
    return out


def monthly(dates, pnl):
    s = pd.Series(np.asarray(pnl, float), index=pd.DatetimeIndex(dates)).dropna()
    m = s.groupby(s.index.tz_localize(None).to_period("M") if s.index.tz is not None else s.index.to_period("M")).mean()
    return m.reindex(pd.period_range("2023-01", "2024-12", freq="M")).fillna(0.0)


def h091():
    L = pd.read_csv(EXP / "E044_validation_events.csv", parse_dates=["d0"])
    U = pd.read_csv(EXP / "E038_validation_events.csv", parse_dates=["d0"])
    U = U[U.shortable.astype(str) == "True"]
    P = pd.read_csv(EXP / "E096_validation_trades.csv", parse_dates=["t"])
    M = pd.DataFrame({"listing_P007": monthly(L.d0, L.short_net), "unlock_P006": monthly(U.d0, -np.expm1(U.car_m5_p5) - 0.003),
                      "pump_P013": monthly(P.t, P.pnl)})
    M["combined"] = M[["listing_P007", "unlock_P006", "pump_P013"]].mean(axis=1)

    def st(x):
        return dict(mean_pct=round(float(x.mean() * 100), 2), t=round(float(nw_tstat(x.values, 2)), 2),
                    sharpe=round(float(x.mean() / x.std(ddof=1) * np.sqrt(12)), 2), worst_pct=round(float(x.min() * 100), 1),
                    months_active=int((x != 0).sum()))
    res = {c: st(M[c]) for c in M.columns}
    res["trades"] = dict(listing=int(L.short_net.notna().sum()), unlock=len(U), pump=len(P))
    res["corr_monthly"] = {f"{a}~{b}": round(float(M[a].corr(M[b])), 2) for i, a in enumerate(M.columns[:3]) for b in M.columns[i + 1:3]}
    best = max(res[c]["sharpe"] for c in ("listing_P007", "unlock_P006", "pump_P013"))
    worst_single = min(res[c]["worst_pct"] for c in ("listing_P007", "unlock_P006", "pump_P013"))
    res["diversifying"] = bool(res["combined"]["sharpe"] > best and res["combined"]["worst_pct"] > worst_single)
    M.to_csv(EXP / "E104_validation_monthly.csv")
    return res


def run():
    res = {"H090": h090(), "H091": h091()}
    print(json.dumps(res, indent=1))
    (EXP / "E104_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    run()
