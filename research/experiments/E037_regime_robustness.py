"""E037 — Robustness of the leverage-regime result (H020/H021) to the regime definition.

Effects (frozen statistics, as E034): H007 daily FM slope (7d residual momentum, original universe) and H016
daily Q1-Q5 3-day funding spread (perp-volume ranks 41-150). Regime variants, all pre-declared and all reported:
  LEV10/12/15/20/25 : median 7d funding of the original 87 perps >= 10/12/15/20/25 %/yr (15 = registered)
  ALTSEASON         : equal-weight top-50 alt 30-day log return minus BTC 30-day log return > 0
  LEV15_AND_ALT     : LEV >= 15% and ALTSEASON
  BTC_BULL          : BTC 00:00 price above its 200-day moving average (discriminator: plain uptrend)
For each variant and period: share of ON days, ON mean (NW t), OFF mean (NW t), ON-OFF diff (HAC t).
Reproduce: python -m research.experiments.E037_regime_robustness
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from research.experiments.E017_xs_mom_robustness import composite, fm_series
from research.experiments.E034_dormancy import day_effect, quintile_spread, regime
from src.data.panel import build_panel, universe
from src.data.store import DISCOVERY_END, HOLDOUT_START
from src.data.xs_panel import build

ROOT = Path(__file__).resolve().parents[2]
LO = pd.Timestamp("2020-01-08", tz="UTC")


def main():
    lev = regime()
    X = build()
    S = composite(X["E"], X["U"])
    cs = X["E"].fillna(0.0).cumsum()
    h007 = fm_series(S, cs.shift(-7) - cs, X["U"], LO, HOLDOUT_START - pd.Timedelta(days=8))
    Pt = build_panel(symbols="all")
    Pt = Pt[(Pt.date >= LO) & (Pt.date < HOLDOUT_START - pd.Timedelta(days=3))]
    h016 = quintile_spread(Pt, universe(Pt, top_n=150, rank_min=41))
    Xa = build(top_n=50, rank_min=1, symbols="all")
    alt = Xa["R"].where(Xa["U"]).mean(axis=1).rolling(30, min_periods=25).sum()
    btc_r = Xa["R"]["BTCUSDT"].rolling(30, min_periods=25).sum()
    btc = Xa["P"]["BTCUSDT"]
    regimes = {f"LEV{int(t * 100)}": (lev >= t).astype(int) for t in (0.10, 0.12, 0.15, 0.20, 0.25)}
    regimes["ALTSEASON"] = ((alt - btc_r) > 0).astype(int).shift(1)          # known at d (uses data to d-1)
    regimes["LEV15_AND_ALT"] = (regimes["LEV15"].reindex(regimes["ALTSEASON"].index).fillna(0) * regimes["ALTSEASON"]).astype(float)
    regimes["BTC_BULL"] = (btc > btc.rolling(200).mean()).astype(int).shift(1)
    res = {}
    for name, on in regimes.items():
        on = on.dropna()
        res[name] = {}
        for part, (lo, hi) in (("2020-22", (LO, DISCOVERY_END)), ("2023-24", (DISCOVERY_END, HOLDOUT_START))):
            o = on[(on.index >= lo) & (on.index < hi)]
            r = {"on_share": round(float(o.mean()), 3)}
            for eff, ser, h in (("H007", h007, 7), ("H016", h016, 3)):
                s = ser[(ser.index >= lo) & (ser.index < hi)]
                if o.sum() < 20 or (o == 0).sum() < 20:
                    r[eff] = None
                    continue
                e = day_effect(s, o, h)
                r[eff] = dict(on_bp=round(1e4 * e["on_mean"], 1), on_t=e["on_t"], off_bp=round(1e4 * e["off_mean"], 1),
                              off_t=e["off_t"], diff_t=e["diff_t"])
            res[name][part] = r
    print(json.dumps(res, indent=1))
    (ROOT / "research/experiments/E037_results.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
