"""Hourly frame joining spot returns, perp returns, open interest and taker flow.

Timing: bar t covers [t, t+1h). OI at bar end = 5-min snapshot stamped t+1h (last snapshot at or
before t+1h). dOI_t = log OI(t+1h) - log OI(t). Taker imbalance from perp klines:
imb_t = 2 * taker_buy_quote / quote_volume - 1  (-1 = all aggressive sells).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.signals.hourly import fwd_sum, highvol_flag, hourly_returns, sigma


def hourly_oi_frame(spot1m: pd.DataFrame, perp1h: pd.DataFrame, metrics: pd.DataFrame) -> pd.DataFrame:
    r = hourly_returns(spot1m)
    idx = r.index
    sig = sigma(r.values)
    oi = metrics.oi.dropna()
    oi_end = oi.reindex(idx + pd.Timedelta(hours=1), method="ffill", tolerance=pd.Timedelta("15min"))
    oi_end.index = idx
    oi_start = oi.reindex(idx, method="ffill", tolerance=pd.Timedelta("15min"))
    d_oi = np.log(oi_end.values) - np.log(oi_start.values)
    f = pd.DataFrame(index=idx)
    f["r"] = r.values
    f["sig"] = sig
    f["u"] = np.clip(r.values / np.roll(sig, 1), -6, 6)
    f["hv"] = highvol_flag(sig)
    f["doi"] = d_oi
    sd = pd.Series(d_oi, idx).rolling(24 * 30, min_periods=24 * 10).std().shift(1)
    f["doi_z"] = (f["doi"] / sd).clip(-6, 6)
    p = perp1h.reindex(idx)
    f["r_perp"] = np.log(p.close).diff().values
    f["imb"] = (2 * p.taker_buy_quote / p.quote_volume - 1).values
    for H in (1, 4):
        f[f"y{H}"] = fwd_sum(r.values, H) / (sig * np.sqrt(H))
        f[f"y{H}_skip1"] = np.roll(f[f"y{H}"].values, -1)  # target starting one bar later (robustness)
        rp = np.nan_to_num(f["r_perp"].values)
        f[f"yp{H}"] = fwd_sum(rp, H) / (sig * np.sqrt(H))
    return f
