"""Leverage-regime indicator (E034 definition) and a nowcast from premium-index klines.

LEV_d = median over the original 87 perps of the trailing-7-day summed funding x 365/7; ON if >= 15%/yr.
Binance publishes funding only in monthly archive files, but premium-index klines daily. Funding per
interval is approximated with Binance's formula F = P + clamp(I - P, -0.05%, +0.05%), I = 0.01% per 8h,
P = mean of the hourly premium-index closes in the interval (8h intervals at 00/08/16 UTC).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

I8 = 0.0001
CLAMP = 0.0005


def funding_from_premium(prem_close: pd.Series) -> pd.Series:
    """prem_close: hourly premium-index close indexed by bar open time (UTC). Returns approx funding per
    settlement, indexed by settlement time (00/08/16 UTC), covering the 8 hourly bars before it."""
    p = prem_close.dropna()
    settle = (p.index + pd.Timedelta(hours=1)).ceil("8h")  # bar [t, t+1h) belongs to the next settlement
    P = p.groupby(settle).mean()
    return P + (I8 - P).clip(-CLAMP, CLAMP)


def lev_from_funding(per_symbol: dict[str, pd.Series]) -> pd.Series:
    """per_symbol: funding per settlement (index = settlement time). Returns daily LEV (annualized)."""
    out = {}
    for s, f in per_symbol.items():
        f = f.copy()
        f.index = f.index.floor("h")
        d = f.groupby(f.index.ceil("1D")).sum().asfreq("1D", fill_value=0.0)
        out[s] = d.rolling(7, min_periods=7).sum()
    return pd.DataFrame(out).median(axis=1) * 365 / 7
