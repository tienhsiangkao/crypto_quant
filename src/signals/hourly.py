"""Hourly volatility-standardized signal frame and registered-hypothesis statistics.

The *same* functions are used for discovery and validation runs (no re-implementation between
phases). Definitions are frozen in research/registry/REGISTRY.md (H001-H003).

  r_t      hourly log close-to-close return (bars with <90% minute coverage -> 0, flagged)
  sigma_t  sqrt(EWMA_{hl=72h}(r^2)) using returns through t       (sign-invariant!)
  u_t      clip(r_t / sigma_{t-1}, -6, 6)
  z_L(t)   sum_{k=0}^{L-1} r_{t-k} / (sigma_t sqrt L)
  y_H(t)   sum_{k=1}^{H} r_{t+k} / (sigma_t sqrt H)
Because sigma depends only on r^2, the sign-flip null r* = s|r| leaves sigma unchanged, so the
null distribution of every statistic can be simulated by flipping signs only.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.statistics.core import resample_ohlcv

HL = 72


def hourly_returns(df1m: pd.DataFrame) -> pd.Series:
    b = resample_ohlcv(df1m, "1h")
    r = np.log(b.close.ffill()).diff()
    r[(b["cov"] < 0.9) | (b["cov"].shift(1) < 0.9)] = 0.0
    return r.fillna(0.0)


def sigma(r: np.ndarray) -> np.ndarray:
    return np.sqrt(pd.Series(r ** 2).ewm(halflife=HL, min_periods=10 * HL // 3).mean().values)


def window_sum(r: np.ndarray, L: int) -> np.ndarray:
    c = np.concatenate([[0.0], np.cumsum(r)])
    out = np.full(len(r), np.nan)
    out[L - 1:] = c[L:] - c[:-L]
    return out


def fwd_sum(r: np.ndarray, H: int) -> np.ndarray:
    c = np.concatenate([[0.0], np.cumsum(r)])
    out = np.full(len(r), np.nan)
    out[: len(r) - H] = c[H + 1:] - c[1: len(r) - H + 1]
    return out


def corr(x, y):
    m = np.isfinite(x) & np.isfinite(y)
    return float(np.corrcoef(x[m], y[m])[0, 1])


def slope(y, x, mask=None):
    m = np.isfinite(x) & np.isfinite(y)
    if mask is not None:
        m &= mask
    x, y = x[m], y[m]
    x = x - x.mean()
    return float(x @ (y - y.mean()) / (x @ x))


# ---- registered statistics -------------------------------------------------------------
def stat_h001(r, sig):
    """corr(u_t, u_{t-24})"""
    u = np.clip(r / np.roll(sig, 1), -6, 6)
    u[:1] = np.nan
    return corr(u[24:], u[:-24])


H002_LS = (12, 24, 72, 168)
H002_H = 24


def stat_h002(r, sig):
    """slope of y_24 on S = mean_L z_L, L in {12,24,72,168}"""
    S = np.mean([window_sum(r, L) / (sig * np.sqrt(L)) for L in H002_LS], axis=0)
    y = fwd_sum(r, H002_H) / (sig * np.sqrt(H002_H))
    return slope(y, S)


H003_CELLS = ((1, 1), (4, 1), (1, 4), (4, 4))


def highvol_flag(sig):
    med = pd.Series(sig).rolling(24 * 90, min_periods=24 * 30).median().values
    return sig > med


def stat_h003(r, sig, hv=None):
    """mean over cells of [slope_lowvol - slope_highvol] of y_H on z_L"""
    hv = highvol_flag(sig) if hv is None else hv
    d = []
    for L, H in H003_CELLS:
        z = window_sum(r, L) / (sig * np.sqrt(L))
        y = fwd_sum(r, H) / (sig * np.sqrt(H))
        d.append(slope(y, z, ~hv) - slope(y, z, hv))
    return float(np.mean(d))


STATS = {"H001": stat_h001, "H002": stat_h002, "H003": stat_h003}


def signflip_null(fn, r, sig, n=500, seed=0, **kw):
    rng = np.random.default_rng(seed)
    a = np.abs(r)
    return np.array([fn(a * rng.choice([-1.0, 1.0], len(a)), sig, **kw) for _ in range(n)])
