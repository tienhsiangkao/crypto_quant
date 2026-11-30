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


def funding_from_premium(prem_close: pd.Series, interval_h: int = 8) -> pd.Series:
    """prem_close: hourly premium-index close indexed by bar open time (UTC). Returns approx funding per
    settlement (every `interval_h` hours, aligned to 00:00 UTC), covering the hourly bars before it.
    Interest component scales with the interval (0.01% per 8h); the +-0.05% clamp is per settlement."""
    p = prem_close.dropna()
    settle = (p.index + pd.Timedelta(hours=1)).ceil(f"{int(interval_h)}h")  # bar [t, t+1h) -> next settlement
    P = p.groupby(settle).mean()
    i = I8 * interval_h / 8
    return P + (i - P).clip(-CLAMP, CLAMP)


def funding_interval(perp: str, asof) -> int:
    """Latest known funding interval (hours) for a perp at/before `asof`, from monthly funding files."""
    from src.data.store import HOLD, PROC
    asof = pd.Timestamp(asof)
    asof = asof.tz_localize("UTC") if asof.tzinfo is None else asof
    best = None
    for root in (PROC, HOLD):
        f = root / f"um_{perp}_funding.parquet"
        if f.exists():
            x = pd.read_parquet(f, columns=["funding_interval_hours"])
            x = x[x.index <= asof]
            if len(x):
                best = int(x.funding_interval_hours.iloc[-1])
    return best or 8


def lev_from_funding(per_symbol: dict[str, pd.Series]) -> pd.Series:
    """per_symbol: funding per settlement (index = settlement time). Returns daily LEV (annualized)."""
    out = {}
    for s, f in per_symbol.items():
        f = f.copy()
        f.index = f.index.floor("h")
        d = f.groupby(f.index.ceil("1D")).sum().asfreq("1D", fill_value=0.0)
        out[s] = d.rolling(7, min_periods=7).sum()
    return pd.DataFrame(out).median(axis=1) * 365 / 7
