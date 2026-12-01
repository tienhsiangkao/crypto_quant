"""E042 — H028: betting against beta in the crypto cross-section, by perp availability (spec: REGISTRY H028).

Reproduce: python -m research.experiments.E042_betting_against_beta discovery|validation|holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from src.data.store import HOLD, LOG, PROC
from src.data.xs_panel import build
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2018-07-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01"),
       "holdout": ("2025-01-01", "2026-10-01")}
PERP_MAP = json.loads((ROOT / "data/manifests/spot_perp_map_2026-11-29.json").read_text())["spot_to_perp"]
COST = 0.0015


def perp_first(ho):
    out = {}
    for s, p in PERP_MAP.items():
        for root in (PROC, HOLD) if ho else (PROC,):
            f = root / f"um_{p}_1h.parquet"
            if f.exists():
                out[s] = pd.read_parquet(f, columns=["close"]).index[0].floor("1D")
                break
    return out


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_1h_all_universe, um_*_1h first dates\tH028 final holdout test (registry)\n")
    X = build(top_n=200, rank_min=1, symbols="all", include_holdout=ho)
    R, U = X["R"], X["U"]
    mkt = R.where(U).mean(axis=1)
    pf = perp_first(ho)
    months = pd.date_range(lo, hi, freq="MS", tz="UTC")
    recs = []
    for d, nxt in zip(months[:-1], months[1:]):
        if nxt > R.index[-1]:
            continue
        past = R.loc[(R.index > d - pd.Timedelta(days=180)) & (R.index <= d)]
        m = mkt.loc[past.index]
        fut = R.loc[(R.index > d) & (R.index <= nxt)]
        for t in U.columns[U.loc[d]]:
            y = past[t]
            ok = y.notna() & m.notna()
            if ok.sum() < 120 or fut[t].notna().mean() < 0.8:
                continue
            b = np.cov(y[ok], m[ok])[0, 1] / np.var(m[ok], ddof=1)
            recs.append(dict(month=d, ticker=t, beta=0.6 * b + 0.4, ret=float(fut[t].sum()),
                             perp=bool(t in pf and pf[t] <= d)))
    D = pd.DataFrame(recs)
    D.to_csv(ROOT / f"research/experiments/E042_{partition}_panel.csv", index=False)

    def bab(df):
        out, raw, fm, legs = {}, {}, {}, {}
        for mth, g in df.groupby("month"):
            if len(g) < 15:
                continue
            q = g.beta.rank(pct=True)
            L, H = g[q <= 1 / 3], g[q > 2 / 3]
            bl, bh = L.beta.mean(), H.beta.mean()
            out[mth] = L.ret.mean() / bl - H.ret.mean() / bh
            raw[mth] = L.ret.mean() - H.ret.mean()
            x = g.beta - g.beta.mean()
            fm[mth] = float((x * g.ret).sum() / (x ** 2).sum())
            legs[mth] = (set(L.ticker), set(H.ticker), bl, bh)
        return pd.Series(out), pd.Series(raw), pd.Series(fm), legs

    res = {"partition": partition, "months": int(D.month.nunique()), "coins_per_month": round(float(D.groupby("month").size().mean()), 1)}
    b, raw, fm, legs = bab(D)
    res["primary_BAB"] = dict(mean_pct=round(float(b.mean() * 100), 2), t=round(float(nw_tstat(b.values, 3)), 2), months=len(b),
                              ann_sharpe=round(float(b.mean() / b.std(ddof=1) * np.sqrt(12)), 2))
    res["raw_low_minus_high"] = dict(mean_pct=round(float(raw.mean() * 100), 2), t=round(float(nw_tstat(raw.values, 3)), 2))
    res["fm_slope_on_beta"] = dict(mean_pct=round(float(fm.mean() * 100), 2), t=round(float(nw_tstat(fm.values, 3)), 2),
                                   market_mean_pct=round(float(mkt.loc[(mkt.index >= lo) & (mkt.index < hi)].resample("MS").sum().mean() * 100), 2))
    for nm, sub in (("no_perp", D[~D.perp]), ("with_perp", D[D.perp])):
        s, r2, f2, _ = bab(sub)
        res[f"BAB_{nm}"] = dict(mean_pct=round(float(s.mean() * 100), 2) if len(s) else None,
                                t=round(float(nw_tstat(s.values, 3)), 2) if len(s) > 6 else None, months=len(s),
                                coins_per_month=round(float(sub.groupby("month").size().mean()), 1) if len(sub) else 0)
    # economics: tradable version on the perp subset (low leg long levered to beta 1, high leg short), costs on turnover
    s, _, _, lg = bab(D[D.perp])
    net, prev = [], {}
    for mth in s.index:
        L, H, bl, bh = lg[mth]
        w = {**{k: 1 / (len(L) * bl) for k in L}, **{k: -1 / (len(H) * bh) for k in H}}
        turn = sum(abs(w.get(k, 0) - prev.get(k, 0)) for k in set(w) | set(prev))
        net.append(s[mth] - COST * turn)
        prev = w
    net = np.array(net)
    if len(net) > 2:
        res["perp_BAB_net"] = dict(mean_pct=round(float(net.mean() * 100), 2), ann_sharpe=round(float(net.mean() / net.std(ddof=1) * np.sqrt(12)), 2),
                                   worst_month_pct=round(float(net.min() * 100), 1))
    res["BAB_by_year_pct"] = {int(y): round(float(g.mean() * 100), 2) for y, g in b.groupby(b.index.year)}
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E042_{partition}_results.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
