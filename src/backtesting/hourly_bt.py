"""Minimal, auditable hourly backtester for continuous target-weight strategies on a perp.

Timing convention (no look-ahead):
  target weight w*_t is computed from information at the close of hour t;
  it is executed at the close of hour t+1 (one full bar of delay, taker);
  the executed weight earns the return from close t+1 to close t+2, etc.
Costs: |Δw| × cost_bps per side, charged at execution. Funding: at each funding timestamp τ,
pnl -= w_held(τ) × funding_rate(τ) (long pays positive funding).
Returns are simple returns on a constant-equity basis (weights are fractions of equity).
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def apply_band(target: np.ndarray, band: float) -> np.ndarray:
    """No-trade band: move to target only when |target - current| > band."""
    w = np.zeros_like(target)
    cur = 0.0
    for i, t in enumerate(target):
        if np.isfinite(t) and abs(t - cur) > band:
            cur = t
        w[i] = cur
    return w


def run(close: pd.Series, target: pd.Series, cost_bps: float, funding: pd.Series | None = None,
        band: float = 0.0, delay: int = 1) -> pd.DataFrame:
    idx = close.index
    tgt = target.reindex(idx).values
    w_exec = apply_band(tgt, band) if band > 0 else np.nan_to_num(tgt)
    w = pd.Series(w_exec, idx).shift(delay).fillna(0.0)  # weight held from close t onward
    ret = close.pct_change().fillna(0.0)
    gross = w.shift(1).fillna(0.0) * ret  # weight at close t-1 earns return over (t-1, t]
    trade = w.diff().abs().fillna(w.abs())
    cost = trade * cost_bps / 1e4
    fund = pd.Series(0.0, idx)
    if funding is not None and len(funding):
        f = funding.copy()
        f.index = f.index.floor("h")
        f = f.groupby(level=0).sum().reindex(idx).fillna(0.0)
        fund = -w.shift(1).fillna(0.0) * f  # position held into the funding timestamp
    return pd.DataFrame({"w": w, "ret": ret, "gross": gross, "cost": cost, "funding": fund,
                         "net": gross - cost + fund, "turnover": trade})


def summary(bt: pd.DataFrame, periods_per_year: int = 8760) -> dict:
    out = {}
    for k in ("gross", "net"):
        x = bt[k] if k == "gross" else bt["net"]
        mu, sd = x.mean() * periods_per_year, x.std() * np.sqrt(periods_per_year)
        eq = (1 + x).cumprod()
        out[f"{k}_ann_ret"] = float(mu)
        out[f"{k}_sharpe"] = float(mu / sd) if sd > 0 else np.nan
        out[f"{k}_maxdd"] = float((eq / eq.cummax() - 1).min())
    out["ann_vol"] = float(bt["net"].std() * np.sqrt(periods_per_year))
    out["ann_turnover"] = float(bt["turnover"].sum() / (len(bt) / periods_per_year))
    out["ann_cost"] = float(bt["cost"].sum() / (len(bt) / periods_per_year))
    out["ann_funding"] = float(bt["funding"].sum() / (len(bt) / periods_per_year))
    out["mean_abs_w"] = float(bt["w"].abs().mean())
    out["mean_w"] = float(bt["w"].mean())
    out["frac_long"] = float((bt["w"] > 0).mean())
    return out
