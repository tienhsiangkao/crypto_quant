"""E113 — H100: distance-method pairs trading among liquid coins (spec: REGISTRY H100).

Timeline per pair (t = 0 is the formation date d, all prices 1): at each close t, first accrue the day's P&L of an open
trade, then execute the action decided at close t-1 (open / close at today's close), then compute today's signal.
Reproduce: python -m research.experiments.E113_pairs_trading discovery|validation|holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from src.data.store import LOG
from src.data.xs_panel import build
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
FORM = {"discovery": ("2019-07-01", "2022-09-01"), "validation": ("2023-01-01", "2024-09-01"), "holdout": ("2025-01-01", "2026-07-01")}
NPAIR, FDAYS, TDAYS, K, COST = 10, 180, 90, 2.0, 0.001


def trade_pair(pa, pb, sig):
    """pa, pb: renormalized price arrays (index 0 = formation date). Returns daily gross P&L, daily cost, trades."""
    N = len(pa) - 1
    g, c, trades = np.zeros(N + 1), np.zeros(N + 1), []
    pos, pend = None, None                       # pos = (sgn, e): sgn +1 means a was higher -> short a, long b
    for t in range(1, N + 1):
        if not (np.isfinite(pa[t]) and np.isfinite(pb[t])):
            if pos is not None:                  # a coin stopped trading: close at the last price (yesterday's close)
                c[t - 1] += 2 * COST
                trades.append(dict(days=t - 1 - pos[1], converged=False, delisted=True))
            return g[1:], c[1:], trades
        if pos is not None:
            sgn, e = pos
            L, S = (pb, pa) if sgn > 0 else (pa, pb)
            g[t] += (L[t] - L[t - 1]) / L[e] - (S[t] - S[t - 1]) / S[e]
        if pend == "open":
            pos = (sgn_p, t)
            c[t] += 2 * COST
        elif pend == "close":
            trades.append(dict(days=t - pos[1], converged=True, delisted=False))
            c[t] += 2 * COST
            pos = None
        pend = None
        s = pa[t] - pb[t]
        if t < N:
            if pos is None and abs(s) > K * sig:
                pend, sgn_p = "open", (1 if s > 0 else -1)
            elif pos is not None and np.sign(s) != pos[0]:
                pend = "close"
    if pos is not None:
        c[N] += 2 * COST
        trades.append(dict(days=N - pos[1], converged=False, delisted=False))
    return g[1:], c[1:], trades


def portfolio(P, R, U, d):
    F = R.loc[(R.index > d - pd.Timedelta(days=FDAYS)) & (R.index <= d)]
    cand = [x for x in U.columns[U.loc[d]] if F[x].notna().all()]
    if len(cand) < 5:
        return None
    NP = np.exp(F[cand].cumsum()).values
    iu = np.triu_indices(len(cand), 1)
    dist = ((NP[:, iu[0]] - NP[:, iu[1]]) ** 2).sum(axis=0)
    T = P.loc[(P.index >= d) & (P.index <= d + pd.Timedelta(days=TDAYS))]
    G, C, trades, names = np.zeros(len(T) - 1), np.zeros(len(T) - 1), [], []
    for k in np.argsort(dist)[:NPAIR]:
        i, j = iu[0][k], iu[1][k]
        a, b = cand[i], cand[j]
        sig = float(np.std(NP[:, i] - NP[:, j], ddof=1))
        g, c, tr = trade_pair((T[a] / T[a].iloc[0]).values, (T[b] / T[b].iloc[0]).values, sig)
        G[:len(g)] += g
        C[:len(c)] += c
        trades += [dict(t, pair=f"{a}-{b}", formed=d) for t in tr]
        names.append(f"{a}-{b}")
    return pd.Series(G / NPAIR, index=T.index[1:]), pd.Series(C / NPAIR, index=T.index[1:]), trades, names, len(cand)


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in FORM[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_1h_all_universe (top-50)\tH100 final holdout test (registry)\n")
    X = build(top_n=50, rank_min=1, symbols="all", include_holdout=ho, hold_only_symbols=ho)
    P, R, U = X["P"], X["R"], X["U"]
    gross, net, trades, pairs, ncand = {}, {}, [], {}, []
    for d in pd.date_range(lo, hi, freq="MS", tz="UTC"):
        out = portfolio(P, R, U, d)
        if out is None:
            continue
        g, c, tr, names, n = out
        gross[d], net[d] = g, g - c
        trades += tr
        pairs[str(d.date())] = names
        ncand.append(n)

    def monthly(S):
        M = pd.DataFrame({k: v.groupby(v.index.tz_localize(None).to_period("M")).sum() for k, v in S.items()})   # month x portfolio
        act = pd.DataFrame({k: v.groupby(v.index.tz_localize(None).to_period("M")).size() for k, v in S.items()}).notna()
        return M.where(act).mean(axis=1)
    mg, mn = monthly(gross), monthly(net)
    st = lambda m: dict(months=len(m), mean_pct=round(float(m.mean() * 100), 3), t=round(float(nw_tstat(m.values, 3)), 2),
                        sharpe=round(float(m.mean() / m.std(ddof=1) * np.sqrt(12)), 2), worst_pct=round(float(m.min() * 100), 2),
                        share_pos=round(float((m > 0).mean()), 3))
    Tr = pd.DataFrame(trades)
    res = {"partition": partition, "portfolios": len(gross), "candidates_median": float(np.median(ncand)),
           "primary_gross": st(mg), "net_40bp_roundtrip": st(mn),
           "pass": bool(mg.mean() > 0 and nw_tstat(mg.values, 3) >= (2.0 if partition == "discovery" else 1.65)),
           "trades": dict(n=len(Tr), per_portfolio=round(len(Tr) / max(len(gross), 1), 1),
                          converged=round(float(Tr.converged.mean()), 3) if len(Tr) else None,
                          delisted=int(Tr.delisted.sum()) if len(Tr) else 0,
                          mean_days_open=round(float(Tr.days.mean()), 1) if len(Tr) else None),
           "by_year_gross_pct": {int(y): round(float(x.mean() * 100), 3) for y, x in mg.groupby(mg.index.year)},
           "most_common_pairs": pd.Series([p for v in pairs.values() for p in v]).value_counts().head(10).to_dict()}
    print(json.dumps(res, indent=1, default=str))
    (ROOT / f"research/experiments/E113_{partition}_results.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
