"""Synthetic-data validation of inference tools (known ground truth)."""
import numpy as np

from src.statistics.core import (acf, block_bootstrap_mean_ci, hill_tail_index, nw_se_mean,
                                 variance_ratio)


def _overlap_sums(n, h, rng):
    e = rng.standard_normal(n + h)
    return np.convolve(e, np.ones(h), "valid")[:n]


def test_nw_coverage_overlapping():
    """NW with lag=h must give ~95% coverage for mean of overlapping h-sums (true mean 0)."""
    rng = np.random.default_rng(1)
    hits = 0
    for _ in range(300):
        x = _overlap_sums(3000, 24, rng)
        se = nw_se_mean(x, 24 * 2)
        hits += abs(x.mean()) < 1.96 * se
    assert 0.90 < hits / 300 < 0.99


def test_naive_se_undercovers():
    rng = np.random.default_rng(2)
    hits = 0
    for _ in range(300):
        x = _overlap_sums(3000, 24, rng)
        hits += abs(x.mean()) < 1.96 * x.std() / np.sqrt(len(x))
    assert hits / 300 < 0.5  # demonstrates why overlap correction is mandatory


def test_block_bootstrap_coverage():
    rng = np.random.default_rng(3)
    hits = 0
    for i in range(150):
        x = _overlap_sums(3000, 12, rng)
        lo, hi = block_bootstrap_mean_ci(x, block=60, n_boot=500, seed=i)
        hits += lo < 0 < hi
    assert 0.85 < hits / 150 <= 1.0


def test_vr_iid():
    rng = np.random.default_rng(4)
    r = rng.standard_t(4, 100000) * 0.01
    vr, z = variance_ratio(r, 10)
    assert abs(vr - 1) < 0.03 and abs(z) < 3


def test_vr_detects_ar():
    rng = np.random.default_rng(5)
    e = rng.standard_normal(100000)
    r = e.copy()
    r[1:] += -0.1 * e[:-1]  # MA(1) reversal
    vr, z = variance_ratio(r, 10)
    assert vr < 0.9 and z < -5


def test_hill_student_t():
    rng = np.random.default_rng(6)
    a = hill_tail_index(rng.standard_t(3, 400000), frac=0.005)
    assert 2.4 < a < 3.6


def test_acf_white():
    rng = np.random.default_rng(7)
    a = acf(rng.standard_normal(50000), 5)
    assert np.all(np.abs(a[1:]) < 0.02)
