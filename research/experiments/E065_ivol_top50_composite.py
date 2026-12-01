"""E065 — H048b: IVOL within the top-50, and an age + (−IVOL) composite (discovery and validation; holdout spent)."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E044_listing_drift import first_day
from research.experiments.E048_price_and_illiquidity import fm
from src.data.xs_panel import build
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]


def spread(D, col, cost=0.0015):
    sp, net, prev = [], [], None
    for m, g in D.groupby("month"):
        q = g[col].rank(pct=True)
        L, S = list(g.ticker[q > 0.8]), list(g.ticker[q <= 0.2])
        s = g.set_index("ticker").ret
        v = s[L].mean() - s[S].mean()
        w = {**{k: 1 / len(L) for k in L}, **{k: -1 / len(S) for k in S}}
        turn = sum(abs(w.get(k, 0) - (prev or {}).get(k, 0)) for k in set(w) | set(prev or {}))
        sp.append(v)
        net.append(v - cost * turn)
        prev = w
    sp, net = np.array(sp), np.array(net)
    return dict(gross_pct=round(float(sp.mean() * 100), 2), t=round(float(nw_tstat(sp, 3)), 2), net_pct=round(float(net.mean() * 100), 2),
                net_sharpe=round(float(net.mean() / net.std(ddof=1) * np.sqrt(12)), 2), worst_pct=round(float(net.min() * 100), 1))


def run():
    X = build(top_n=200, rank_min=1, symbols="all")
    R, U, qv30 = X["R"], X["U"], X["qv30"]
    mkt = R.where(U).mean(axis=1)
    AB = R.sub(mkt, axis=0)
    rk = qv30.where(U).rank(axis=1, ascending=False)
    first = {s: first_day("spot", s, False) for s in R.columns}
    out = {}
    for part, (lo, hi) in {"discovery": ("2019-07-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01")}.items():
        months = pd.date_range(lo, hi, freq="MS", tz="UTC")
        rows = []
        for d, nxt in zip(months[:-1], months[1:]):
            seg = AB.loc[(AB.index > d) & (AB.index <= nxt)]
            past = R.loc[(R.index > d - pd.Timedelta(days=30)) & (R.index <= d)]
            m = mkt.loc[past.index]
            for t in U.columns[U.loc[d]]:
                y = past[t]
                ok = y.notna() & m.notna()
                if ok.sum() < 20 or first.get(t) is None or seg[t].notna().mean() < 0.8:
                    continue
                b = np.polyfit(m[ok], y[ok], 1)
                rows.append(dict(month=d, ticker=t, ret=float(seg[t].sum()), ivol=float((y[ok] - np.polyval(b, m[ok])).std()),
                                 logage=float(np.log(max((d - first[t]).days, 1))), top50=bool(rk.at[d, t] <= 50)))
        D = pd.DataFrame(rows)
        T = D[D.top50]
        b = fm(T, ["ivol"])["ivol"]
        D["neg_ivol"] = -D.ivol
        D["comp"] = D.groupby("month").logage.rank(pct=True) + D.groupby("month").neg_ivol.rank(pct=True)
        out[part] = dict(top50_ivol=dict(slope_pct=round(float(b.mean() * 100), 2), t=round(float(nw_tstat(b.values, 3)), 2),
                                         coins=round(float(T.groupby("month").size().mean()), 1)),
                         spread_age=spread(D, "logage"), spread_low_ivol=spread(D, "neg_ivol"), spread_composite=spread(D, "comp"))
    print(json.dumps(out, indent=1))
    (ROOT / "research/experiments/E065_results.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    run()
