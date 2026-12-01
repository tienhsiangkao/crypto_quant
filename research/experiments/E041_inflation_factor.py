"""E041 — H027: coins with high scheduled linear emissions underperform (spec: REGISTRY H027).

Reproduce: python -m research.experiments.E041_inflation_factor discovery|validation|holdout
"""
import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from src.data.store import LOG
from src.data.unlocks import build_supply
from src.data.xs_panel import build
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2018-01-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01"),
       "holdout": ("2025-01-01", "2026-10-01")}
CACHE = ROOT / "data/processed/unlock_supply_snap_2026-11-30.pkl"
MIN_COINS, COST = 15, 0.0015


def supply():
    if not CACHE.exists():
        with CACHE.open("wb") as fh:
            pickle.dump(build_supply(), fh)
    with CACHE.open("rb") as fh:
        return pickle.load(fh)


def signals(S, d, nxt):
    """LIN, TOTAL, SELLER-linear emission over (d, d+30d] as a share of documented unlocked supply at d."""
    w = pd.date_range(d + pd.Timedelta(days=1), d + pd.Timedelta(days=30), freq="1D")
    out = {}
    for t, v in S.items():
        tot = v["total"]
        if tot.index[0] > d:                 # schedule not documented at d
            continue
        base = float(tot.asof(d))
        if not base > 0:
            continue
        inc = tot.reindex(w.union([d])).ffill().diff().reindex(w).fillna(0.0)
        sinc = v["seller"].reindex(w.union([d])).ffill().diff().reindex(w).fillna(0.0)
        lin_mask = ~w.isin(list(v["cliff_days"]))
        out[t] = dict(LIN=max(float(inc[lin_mask].sum()), 0.0) / base, TOTAL=max(float(inc.sum()), 0.0) / base,
                      SELL=max(float(sinc[lin_mask].sum()), 0.0) / base)
    return pd.DataFrame(out).T


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_1h_all_universe\tH027 final holdout test (registry)\n")
    S = supply()
    E = pd.read_parquet(ROOT / "data/processed/unlock_events.parquet")
    E["pct"] = E.seller_pct.fillna(0) + E.other_pct.fillna(0)
    big = E[E.pct >= 0.02]
    X = build(top_n=300, rank_min=1, symbols="all", include_holdout=ho)
    R, U300, qv30 = X["R"], X["U"], X["qv30"]
    U200 = U300 & (qv30.where(U300).rank(axis=1, ascending=False) <= 200)
    mkt = R.where(U200).mean(axis=1)
    AB = R.sub(mkt, axis=0)
    months = pd.date_range(lo, hi, freq="MS", tz="UTC")
    rows = []
    for d, nxt in zip(months[:-1], months[1:]):
        if d not in U300.index or nxt > AB.index[-1]:
            continue
        sig = signals(S, d, nxt)
        univ = [t for t in sig.index if t in U300.columns and bool(U300.at[d, t])]
        seg = AB.loc[(AB.index > d) & (AB.index <= nxt)]
        for t in univ:
            a = seg[t]
            if a.notna().mean() < 0.8:
                continue
            excl = bool(((big.ticker == t) & (big.day >= d - pd.Timedelta(days=5)) & (big.day <= nxt + pd.Timedelta(days=5))).any())
            rows.append(dict(month=d, ticker=t, ret=float(a.sum()), excl=excl, **sig.loc[t].to_dict()))
    D = pd.DataFrame(rows)
    D.to_csv(ROOT / f"research/experiments/E041_{partition}_panel.csv", index=False)

    def slope_series(df, col):
        out = {}
        for m, g in df.groupby("month"):
            if len(g) < MIN_COINS:
                continue
            x = g[col].rank(pct=True) - 0.5
            x = x - x.mean()
            if (x ** 2).sum() == 0:
                continue
            out[m] = float((x * g.ret).sum() / (x ** 2).sum())
        return pd.Series(out)

    def tercile(df, col):
        sp = {}
        for m, g in df.groupby("month"):
            if len(g) < MIN_COINS:
                continue
            q = g[col].rank(pct=True, method="average")
            sp[m] = (g.ret[q > 2 / 3].mean(), g.ret[q <= 1 / 3].mean(), set(g.ticker[q > 2 / 3]), set(g.ticker[q <= 1 / 3]))
        return sp

    res = {"partition": partition}
    prim = D[~D.excl]
    b = slope_series(prim, "LIN")
    res["primary"] = dict(mean_bp=round(float(b.mean() * 1e4), 1), t=round(float(nw_tstat(b.values, 3)), 2), months=len(b),
                          coins_per_month=round(float(prim.groupby("month").size().reindex(b.index).mean()), 1),
                          share_LIN_zero=round(float((prim.LIN == 0).mean()), 3))
    for nm, df, col in (("total_no_exclusion", D, "TOTAL"), ("seller_linear", prim, "SELL"), ("LIN_no_exclusion", D, "LIN")):
        s = slope_series(df, col)
        res[nm] = dict(mean_bp=round(float(s.mean() * 1e4), 1), t=round(float(nw_tstat(s.values, 3)), 2), months=len(s))
    # tercile spread and economics: long bottom / short top tercile, equal weight
    tc = tercile(prim, "LIN")
    gross, net, prev = [], [], None
    for m in sorted(tc):
        top, bot, T, B = tc[m]
        if np.isnan(top) or np.isnan(bot):
            continue
        g = bot - top
        w = {**{k: 1 / len(B) for k in B}, **{k: -1 / len(T) for k in T}}
        turn = sum(abs(w.get(k, 0) - (prev or {}).get(k, 0)) for k in set(w) | set(prev or {}))
        gross.append(g)
        net.append(g - COST * turn)
        prev = w
    gross, net = np.array(gross), np.array(net)
    res["tercile"] = dict(spread_top_minus_bottom_bp=round(float(-gross.mean() * 1e4), 1), months=len(gross),
                          ls_gross_bp=round(float(gross.mean() * 1e4), 1), ls_net_bp=round(float(net.mean() * 1e4), 1),
                          ls_net_sharpe=round(float(net.mean() / net.std(ddof=1) * np.sqrt(12)), 2) if len(net) > 2 else None,
                          ls_t=round(float(nw_tstat(gross, 3)), 2), hit=round(float((net > 0).mean()), 3))
    res["primary_by_year_bp"] = {int(y): round(float(g.mean() * 1e4), 1) for y, g in b.groupby(b.index.year)}
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E041_{partition}_results.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
