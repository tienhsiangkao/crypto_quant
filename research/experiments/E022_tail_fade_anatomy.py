"""E022 — Why does H009 not translate into a BTC-hedged short book? (exploratory, DISCOVERY only)
(a) winner-decile demeaned 7d residual return split by perp-shortability at d;
(b) winner-decile return relative to BTC (residual, not demeaned) vs relative to the tail universe;
(c) within-tail market-neutral version: short winners (perp-tradable), long equal-weight tail universe.
Reproduce: python -m research.experiments.E022_tail_fade_anatomy
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from research.experiments.E017_xs_mom_robustness import H, composite
from research.experiments.E021_tail_fade_strategy import MAP, perp_daily
from src.data.store import DISCOVERY_END
from src.data.xs_panel import build
from src.statistics.core import nw_se_mean

ROOT = Path(__file__).resolve().parents[2]
X = build(top_n=200, rank_min=51, symbols="all")
E, U = X["E"], X["U"]
S = composite(E, U)
cs = E.fillna(0).cumsum()
Y = cs.shift(-H) - cs
days = S.index
cols = [c for c in S.columns if c in MAP]
PX, _, first = perp_daily(sorted({MAP[c] for c in cols}), False)
PX = PX.reindex(days)
perp_ok = pd.DataFrame(False, index=days, columns=S.columns)
for c in cols:
    if MAP[c] in PX:
        perp_ok[c] = PX[MAP[c]].notna() & ((days - first[MAP[c]]).days >= 30)
rows = []
for d in days[(days >= "2019-06-01") & (days < DISCOVERY_END - pd.Timedelta(days=H + 1))]:
    m = U.loc[d] & S.loc[d].notna() & Y.loc[d].notna()
    if m.sum() < 30:
        continue
    r = S.loc[d][m].rank(pct=True)
    y = Y.loc[d][m]
    ybar = y.mean()
    win = r > 0.9
    po = perp_ok.loc[d][m]
    rows.append(dict(d=d, univ_resid=ybar, win_resid=y[win].mean(), win_dm=(y[win] - ybar).mean(),
                     win_perp_dm=(y[win & po] - ybar).mean() if (win & po).any() else np.nan,
                     win_noperp_dm=(y[win & ~po] - ybar).mean() if (win & ~po).any() else np.nan,
                     frac_win_perp=float(po[win].mean())))
D = pd.DataFrame(rows).set_index("d")
def s(x):
    x = x.dropna()
    return dict(mean_bp=round(float(1e4 * x.mean()), 1), t=round(float(x.mean() / nw_se_mean(x.values, 2 * H)), 2), n=len(x))
res = {"universe_mean_resid_vs_BTC": s(D.univ_resid), "winners_resid_vs_BTC": s(D.win_resid),
       "winners_vs_tail_universe": s(D.win_dm), "winners_WITH_perp_vs_universe": s(D.win_perp_dm),
       "winners_WITHOUT_perp_vs_universe": s(D.win_noperp_dm), "frac_winners_shortable": round(float(D.frac_win_perp.mean()), 3),
       "by_year_universe_resid_bp": {int(y): round(float(1e4 * g.mean()), 1) for y, g in D.univ_resid.groupby(D.index.year)},
       "by_year_winners_with_perp_dm_bp": {int(y): round(float(1e4 * g.mean()), 1) for y, g in D.win_perp_dm.groupby(D.index.year)},
       "by_year_winners_without_perp_dm_bp": {int(y): round(float(1e4 * g.mean()), 1) for y, g in D.win_noperp_dm.groupby(D.index.year)}}
print(json.dumps(res, indent=1))
(ROOT / "research/experiments/E022_results.json").write_text(json.dumps(res, indent=1))
