"""E123 — H110: causal EMD trend (Huang et al. 1998) vs the simple H017 trend; plus a non-causal leakage demonstration.

Framework = E031 (H017). Reproduce: python -m research.experiments.E123_emd_trend discovery|validation|holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from PyEMD import EMD

import src  # noqa: F401
from research.experiments.E031_longhorizon_tsmom import stats
from src.data.store import LOG
from src.data.xs_panel import build
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2019-01-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01"), "holdout": ("2025-01-01", "2026-11-01")}
LS, COST, NWIN, MINPER = (30, 90, 180, 365), 15.0, 512, 120


def slow_component(y):
    imfs = EMD()(y)
    n = len(y)
    slow = np.zeros(n)
    for k, f in enumerate(imfs):
        if k == len(imfs) - 1:                                     # PyEMD returns the residue as the last row
            slow += f
            continue
        zc = int(np.sum(np.diff(np.sign(f)) != 0))
        if zc == 0 or 2 * n / zc >= MINPER:
            slow += f
    return slow


def emd_sig(y):
    s = slow_component(y)
    return 1.0 if s[-1] > s[-31] else 0.0


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_1h_all_universe (top-50)\tH110 final holdout test (registry)\n")
    X = build(top_n=50, rank_min=1, symbols="all", include_holdout=ho, hold_only_symbols=ho)
    P, R, U = X["P"], X["R"], X["U"].copy()
    lp = np.log(P)
    h17 = (sum(np.sign(lp - lp.shift(L)) for L in LS) / len(LS)).clip(lower=0)
    vol = R.rolling(60, min_periods=40).std() * np.sqrt(365)
    full = lp.rolling(NWIN, min_periods=NWIN).count() == NWIN
    ret = P.pct_change(fill_method=None).fillna(0.0)
    days = P.index
    reb = [d for d in days if d.day == 1 and lo <= d < hi]
    S = {"emd": {}, "h017": {}, "emd_noncausal": {}, "bench": {}}
    slow_full = {}
    elig_n = []
    for d in reb:
        e = [c for c in U.columns if U.at[d, c] and full.at[d, c] and np.isfinite(vol.at[d, c]) and vol.at[d, c] > 0]
        elig_n.append(len(e))
        for c in e:
            y = lp[c].loc[:d].values[-NWIN:]
            S["emd"][(d, c)] = emd_sig(y)
            S["h017"][(d, c)] = float(h17.at[d, c])
            S["bench"][(d, c)] = 1.0
            if c not in slow_full:                                   # non-causal: one decomposition through the partition end
                z = lp[c].loc[: hi - pd.Timedelta(days=1)].dropna()
                slow_full[c] = pd.Series(slow_component(z.values), index=z.index)
            sf = slow_full[c]
            i = sf.index.get_indexer([d])[0]
            S["emd_noncausal"][(d, c)] = 1.0 if i >= 30 and sf.iloc[i] > sf.iloc[i - 30] else 0.0

    def book(sig):
        W = pd.DataFrame(0.0, index=days, columns=P.columns)
        for i, d in enumerate(reb):
            ws = {c: v for (dd, c), v in sig.items() if dd == d}
            if not ws:
                continue
            n = len(ws)
            w = pd.Series({c: v * 0.40 / vol.at[d, c] / n for c, v in ws.items()})
            start = d + pd.Timedelta(days=1)
            end = reb[i + 1] + pd.Timedelta(days=1) if i + 1 < len(reb) else hi + pd.Timedelta(days=1)
            W.loc[(W.index >= start) & (W.index < end), w.index] = w.values
        Wh = W.shift(1).fillna(0.0)
        dly = (Wh * ret).sum(axis=1) - W.diff().abs().sum(axis=1).fillna(0.0) * COST / 1e4
        dly = dly[(dly.index > lo) & (dly.index < hi + pd.Timedelta(days=1))]
        return (1 + dly).groupby(dly.index.tz_localize(None).to_period("M")).prod() - 1

    M = {k: book(v) for k, v in S.items()}
    res = {"partition": partition, "rebalances": len(reb), "eligible_median": float(np.median(elig_n)),
           "share_long": {k: round(float(np.mean(list(v.values()))), 3) for k, v in S.items()},
           "agreement_emd_vs_h017_sign": round(float(np.mean([(S["emd"][k] > 0) == (S["h017"][k] > 0) for k in S["emd"]])), 3)}
    for k, m in M.items():
        res[k] = stats(m)
        if k != "bench":
            o = sm.OLS(m.values, sm.add_constant(M["bench"].reindex(m.index).values)).fit(cov_type="HAC", cov_kwds={"maxlags": 3})
            res[k] |= {"alpha_ann": round(float(o.params[0] * 12), 4), "alpha_t": round(float(o.tvalues[0]), 2)}
    diff = (M["emd"] - M["h017"]).dropna()
    res["primary_emd_minus_h017"] = dict(months=len(diff), mean_pct=round(float(diff.mean() * 100), 3), t=round(float(nw_tstat(diff.values, 3)), 2))
    nc = (M["emd_noncausal"] - M["emd"]).dropna()
    res["leakage_noncausal_minus_causal"] = dict(mean_pct=round(float(nc.mean() * 100), 3), t=round(float(nw_tstat(nc.values, 3)), 2))
    res["pass"] = bool(diff.mean() > 0 and res["primary_emd_minus_h017"]["t"] >= (2.0 if partition == "discovery" else 1.65))
    # BTC alone, monthly, long/flat: causal EMD vs 200-day MA vs buy-and-hold (descriptive)
    b = P["BTCUSDT"]
    lb = np.log(b)
    sig_b = {"emd": [], "ma200": []}
    for d in reb:
        sig_b["emd"].append(emd_sig(lb.loc[:d].values[-NWIN:]))
        sig_b["ma200"].append(float(b.at[d] > b.loc[:d].iloc[-200:].mean()))
    rb = b.pct_change(fill_method=None)
    mb = (1 + rb[(rb.index > lo) & (rb.index <= hi)]).groupby(rb[(rb.index > lo) & (rb.index <= hi)].index.tz_localize(None).to_period("M")).prod() - 1
    res["btc_buy_hold"] = stats(mb)
    for k, v in sig_b.items():
        s = pd.Series(v, index=pd.DatetimeIndex(reb).tz_localize(None).to_period("M")).reindex(mb.index).fillna(0.0)
        res[f"btc_{k}_long_flat"] = stats(mb * s) | {"share_long": round(float(s.mean()), 3)}
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E123_{partition}_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
