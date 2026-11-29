"""Position-accounting tests for the hourly backtester."""
import numpy as np
import pandas as pd

from src.backtesting.hourly_bt import apply_band, run


def _px(vals):
    idx = pd.date_range("2020-01-01", periods=len(vals), freq="h", tz="UTC")
    return pd.Series(vals, idx, dtype=float)


def test_no_lookahead_delay():
    # price jumps +10% at bar 3; a perfect-foresight signal at bar 2 must NOT capture it with delay=1
    close = _px([100, 100, 100, 110, 110, 110])
    tgt = pd.Series([0, 0, 1, 0, 0, 0], close.index, dtype=float)
    bt = run(close, tgt, cost_bps=0)
    assert abs(bt.gross.sum()) < 1e-12


def test_captures_with_signal_two_bars_early():
    close = _px([100, 100, 100, 110, 110, 110])
    tgt = pd.Series([0, 1, 1, 0, 0, 0], close.index, dtype=float)  # known at close of bar 1
    bt = run(close, tgt, cost_bps=0)
    assert abs(bt.gross.sum() - 0.10) < 1e-12


def test_costs_round_trip():
    close = _px([100] * 6)
    tgt = pd.Series([1, 1, 0, 0, 0, 0], close.index, dtype=float)
    bt = run(close, tgt, cost_bps=10)
    assert abs(bt.cost.sum() - 2 * 10 / 1e4) < 1e-12


def test_funding_sign():
    close = _px([100] * 6)
    tgt = pd.Series([1.0] * 6, close.index)
    f = pd.Series([0.001], [close.index[4]])
    bt = run(close, tgt, cost_bps=0, funding=f)
    assert abs(bt.funding.sum() + 0.001) < 1e-12  # long pays positive funding


def test_band():
    w = apply_band(np.array([0.1, 0.3, 0.35, 0.0, -0.5]), 0.2)
    assert list(w) == [0.0, 0.3, 0.3, 0.0, -0.5]
