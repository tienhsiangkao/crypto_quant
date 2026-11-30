"""E035 — H022: equal-weight tail basket vs the same basket excluding non-shortable recent winners.

Weekly (Monday 00:00 UTC) rebalance; entry at next day's 00:00 price, held 7 days; costs 30 bp/side on
weight changes. Integrity (amendment 2026-11-30, after a first run exposed COCOS/DREP token swaps showing
+161,800% / +12,000% weeks): weekly returns come from daily log returns and coin-weeks with any non-trading
day are dropped. Exclusion: top decile of the H007 composite within ranks 51-200 AND no Binance USD-M perp
listed >= 30 days. Statistic: weekly net (filtered - baseline), NW t lag 1.
Reproduce: python -m research.experiments.E035_avoid_unshortable_winners discovery
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from research.experiments.E017_xs_mom_robustness import composite
from research.experiments.E021_tail_fade_strategy import MAP
from src.data.store import DISCOVERY_END, HOLDOUT_START, PROC
from src.data.xs_panel import build
from src.statistics.core import nw_se_mean

ROOT = Path(__file__).resolve().parents[2]
COST = 30.0


def perp_first_dates():
    out = {}
    for c, p in MAP.items():
        f = PROC / f"um_{p}_1h.parquet"
        if f.exists():
            out[c] = pd.read_parquet(f, columns=["close"]).index[0]
    return out


def run(partition="discovery"):
    lo, hi = {"discovery": (pd.Timestamp("2019-06-01", tz="UTC"), DISCOVERY_END),
              "validation": (DISCOVERY_END, HOLDOUT_START)}[partition]
    X = build(top_n=200, rank_min=51, symbols="all")
    P, E, U = X["P"], X["E"], X["U"]
    S = composite(E, U)
    first = perp_first_dates()
    R = X["R"]  # daily log returns; NaN across relaunches/halts (xs_panel integrity rules)
    mondays = [d for d in P.index if d.dayofweek == 0 and lo <= d and d + pd.Timedelta(days=8) < hi]
    rows, prev = [], {"base": pd.Series(dtype=float), "filt": pd.Series(dtype=float)}
    for d in mondays:
        mem = U.loc[d] & S.loc[d].notna()
        coins = mem[mem].index
        if len(coins) < 30:
            continue
        r = S.loc[d, coins].rank(pct=True)
        shortable = pd.Series({c: (c in first and (d - first[c]).days >= 30) for c in coins})
        excl = (r > 0.9) & ~shortable
        e, x = d + pd.Timedelta(days=1), d + pd.Timedelta(days=8)
        win = R.loc[(R.index > e) & (R.index <= x), coins]
        traded = win.notna().all()          # integrity: drop coin-weeks spanning a halt/redenomination
        coins = coins[traded.values]
        excl = excl[traded.values]
        ret = np.expm1(win[coins].sum())
        out = {"d": d, "n": len(coins), "n_excl": int(excl.sum())}
        for name, members in (("base", coins), ("filt", coins[~excl.values])):
            w = pd.Series(1.0 / len(members), index=members)
            to = w.sub(prev[name], fill_value=0.0).abs().sum()
            out[name] = float((w * ret[members]).sum() - to * COST / 1e4)
            prev[name] = w
        out["excluded_ret"] = float(ret[excl].mean()) if excl.any() else np.nan
        rows.append(out)
    D = pd.DataFrame(rows).set_index("d")
    diff = D.filt - D.base
    res = {"partition": partition, "n_weeks": len(D), "avg_universe": round(float(D.n.mean()), 1),
           "avg_excluded": round(float(D.n_excl.mean()), 2),
           "diff_mean_bp_week": round(float(1e4 * diff.mean()), 2), "diff_t": round(float(diff.mean() / nw_se_mean(diff.values, 1)), 2),
           "diff_ann": round(float(diff.mean() * 52), 4), "frac_weeks_pos": round(float((diff > 0).mean()), 3),
           "excluded_coins_mean_ret_bp": round(float(1e4 * D.excluded_ret.mean()), 1),
           "basket_mean_ret_bp": round(float(1e4 * D.base.mean()), 1),
           "base_ann": round(float((1 + D.base).prod() ** (52 / len(D)) - 1), 4),
           "filt_ann": round(float((1 + D.filt).prod() ** (52 / len(D)) - 1), 4),
           "by_year_diff_bp": {int(y): round(float(1e4 * g.mean()), 1) for y, g in diff.groupby(diff.index.year)}}
    print(json.dumps(res, indent=1))
    D.to_csv(ROOT / f"research/experiments/E035_{partition}_weeks.csv")
    (ROOT / f"research/experiments/E035_{partition}_results.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
