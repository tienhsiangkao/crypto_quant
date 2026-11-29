"""Core statistical tools with dependence-aware inference."""
from __future__ import annotations

import numpy as np
import pandas as pd


def resample_ohlcv(df1m: pd.DataFrame, rule: str) -> pd.DataFrame:
    """Aggregate 1m bars to `rule` bars (left-labelled, UTC). Missing minutes stay missing;
    a bar's `cov` = fraction of minutes present."""
    g = df1m.resample(rule, label="left", closed="left")
    out = pd.DataFrame({
        "open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(),
        "close": g["close"].last(), "volume": g["volume"].sum(),
        "quote_volume": g["quote_volume"].sum(), "n_trades": g["n_trades"].sum(),
        "taker_buy_quote": g["taker_buy_quote"].sum(),
        "cov": g["close"].count() / g["close"].size().clip(lower=1),
    })
    return out


def log_returns(close: pd.Series) -> pd.Series:
    return np.log(close).diff()


def nw_se_mean(x: np.ndarray, lags: int) -> float:
    """Newey-West (Bartlett) standard error of the sample mean."""
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    n = len(x)
    u = x - x.mean()
    s = u @ u / n
    for k in range(1, min(lags, n - 1) + 1):
        w = 1 - k / (lags + 1)
        s += 2 * w * (u[k:] @ u[:-k]) / n
    return float(np.sqrt(max(s, 0) / n))


def nw_tstat(x, lags):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    return float(x.mean() / nw_se_mean(x, lags)) if len(x) > 2 else np.nan


def block_bootstrap_mean_ci(x, block: int, n_boot: int = 2000, alpha: float = 0.05,
                            seed: int = 0) -> tuple[float, float]:
    """Circular moving-block bootstrap CI for the mean."""
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    n = len(x)
    if n < 2 * block:
        return (np.nan, np.nan)
    rng = np.random.default_rng(seed)
    nb = int(np.ceil(n / block))
    xx = np.concatenate([x, x[:block]])
    cs = np.concatenate([[0], np.cumsum(xx)])
    starts = rng.integers(0, n, size=(n_boot, nb))
    sums = (cs[starts + block] - cs[starts]).sum(axis=1)
    means = sums / (nb * block)
    return tuple(np.quantile(means, [alpha / 2, 1 - alpha / 2]))


def acf(x, nlags: int) -> np.ndarray:
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    u = x - x.mean()
    d = u @ u
    return np.array([1.0] + [(u[k:] @ u[:-k]) / d for k in range(1, nlags + 1)])


def hill_tail_index(x, frac: float = 0.01) -> float:
    """Hill estimator of the tail index alpha on |x| upper tail."""
    a = np.sort(np.abs(np.asarray(x, float)[np.isfinite(x)]))[::-1]
    k = max(int(len(a) * frac), 10)
    return float(1.0 / np.mean(np.log(a[:k] / a[k])))


def variance_ratio(r, q: int) -> tuple[float, float]:
    """Lo-MacKinlay VR(q) with heteroskedasticity-robust z-statistic."""
    r = np.asarray(r, float)
    r = r[np.isfinite(r)]
    n = len(r)
    mu = r.mean()
    e = r - mu
    s1 = e @ e / n
    rq = np.convolve(r, np.ones(q), "valid") - q * mu
    sq = rq @ rq / (len(rq) * q)
    vr = sq / s1
    e2 = e ** 2
    theta = 0.0
    for j in range(1, q):
        delta = (e2[j:] @ e2[:-j]) / (e2.sum() ** 2) * n  # ~1 under iid
        theta += (2 * (q - j) / q) ** 2 * delta  # asymptotic var of sqrt(n)(VR-1)
    return float(vr), float((vr - 1) / np.sqrt(theta / n))


def eff_n_overlap(n: int, h: int) -> float:
    """Approximate number of independent observations for overlapping h-step sums."""
    return n / h
