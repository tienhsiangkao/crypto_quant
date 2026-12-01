"""E068 — H051: IVOL and age factors split by shortability (perp listed >= 30 days), plus shortable-only books.

Reproduce: python -m research.experiments.E068_shortability_split discovery|validation
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E044_listing_drift import PERP_MAP, first_day
from research.experiments.E048_price_and_illiquidity import fm
from research.experiments.E067_funding_level import perp_data
from src.data.xs_panel import build
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2019-07-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01")}
COST = 0.0015


def st(x):
    x = np.asarray(x, float)
    return dict(mean_pct=round(float(x.mean() * 100), 2), t=round(float(nw_tstat(x, 3)), 2), months=len(x))


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    X = build(top_n=200, rank_min=1, symbols="all")
    R, U = X["R"], X["U"]
    mkt = R.where(U).mean(axis=1)
    AB = R.sub(mkt, axis=0)
    months = list(pd.date_range(lo, hi, freq="MS", tz="UTC"))
    pairs = [(d, n) for d, n in zip(months[:-1], months[1:]) if n <= AB.index[-1]]
    syms = {t for d, _ in pairs for t in U.columns[U.loc[d]]}
    PD = {t: perp_data(PERP_MAP[t]) for t in syms if PERP_MAP.get(t)}
    first = {t: first_day("spot", t, False) for t in syms}
    rows = []
    for d, nxt in pairs:
        seg = AB.loc[(AB.index > d) & (AB.index <= nxt)]
        past = R.loc[(R.index > d - pd.Timedelta(days=30)) & (R.index <= d)]
        m = mkt.loc[past.index]
        for t in U.columns[U.loc[d]]:
            y = past[t]
            ok = y.notna() & m.notna()
            if ok.sum() < 20 or first.get(t) is None or seg[t].notna().mean() < 0.8:
                continue
            b = np.polyfit(m[ok], y[ok], 1)
            pdx = PD.get(t)
            short = bool(pdx is not None and pdx[3] <= d - pd.Timedelta(days=30))
            pret = fpaid = np.nan
            if short:
                _, fr_raw, pc, _ = pdx
                a, z = pc.loc[:d].dropna(), pc.loc[:nxt].dropna()
                if len(a) and a.index[-1] >= d - pd.Timedelta(days=2):
                    pret = float(z.iloc[-1] / a.iloc[-1] - 1)
                    fpaid = float(fr_raw.loc[(fr_raw.index > d) & (fr_raw.index <= nxt)].sum())
            rows.append(dict(month=d, ticker=t, ret=float(seg[t].sum()), short=short, pret=pret, fpaid=fpaid,
                             ivol=float((y[ok] - np.polyval(b, m[ok])).std()), logage=float(np.log(max((d - first[t]).days, 1)))))
    D = pd.DataFrame(rows)
    res = {"partition": partition, "months": int(D.month.nunique()),
           "coins_per_month": {"shortable": round(float(D[D.short].groupby("month").size().mean()), 1),
                               "non_shortable": round(float(D[~D.short].groupby("month").size().mean()), 1)}}
    for c in ("ivol", "logage"):
        bs, bn = fm(D[D.short], [c])[c], fm(D[~D.short], [c])[c]
        both = pd.concat([bn.rename("n"), bs.rename("s")], axis=1).dropna()
        res[c] = {"shortable": st(bs), "non_shortable": st(bn), "non_minus_short": st(both.n - both.s)}
    # shortable-only books on perps (price + funding), long low-IVOL / old / composite
    S = D[D.short].dropna(subset=["pret"]).copy()
    S["comp"] = S.groupby("month").logage.rank(pct=True) + S.groupby("month").ivol.rank(pct=True, ascending=False)
    for nm, col, asc in (("book_low_ivol", "ivol", False), ("book_old_age", "logage", True), ("book_composite", "comp", True)):
        px, fd, net, prev = [], [], [], None
        for _, g in S.groupby("month"):
            if len(g) < 20:
                continue
            q = g[col].rank(pct=True, ascending=asc)
            L, Sh = g[q > 0.8], g[q <= 0.2]
            p_sp, f_sp = L.pret.mean() - Sh.pret.mean(), Sh.fpaid.mean() - L.fpaid.mean()
            w = {**{k: 1 / len(L) for k in L.ticker}, **{k: -1 / len(Sh) for k in Sh.ticker}}
            turn = sum(abs(w.get(k, 0) - (prev or {}).get(k, 0)) for k in set(w) | set(prev or {}))
            px.append(p_sp)
            fd.append(f_sp)
            net.append(p_sp + f_sp - COST * turn)
            prev = w
        net = np.array(net)
        res[nm] = dict(months=len(net), price_pct=round(float(np.mean(px) * 100), 2), funding_pct=round(float(np.mean(fd) * 100), 2),
                       net_pct=round(float(net.mean() * 100), 2), net_t=round(float(nw_tstat(net, 3)), 2),
                       net_sharpe=round(float(net.mean() / net.std(ddof=1) * np.sqrt(12)), 2), worst_pct=round(float(net.min() * 100), 1))
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E068_{partition}_results.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
