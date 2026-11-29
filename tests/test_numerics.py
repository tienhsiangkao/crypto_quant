"""Guard against the numexpr/numpy-2.4 miscomputation incident (2026-11-29)."""
import numpy as np
import pandas as pd

import src  # noqa: F401  (sets the safety options)


def test_accelerators_disabled():
    assert pd.get_option("compute.use_numexpr") is False
    assert pd.get_option("compute.use_bottleneck") is False


def test_large_frame_arithmetic_matches_numpy():
    rng = np.random.default_rng(0)
    A = pd.DataFrame(rng.standard_normal((24840, 87)))
    B = pd.DataFrame(rng.standard_normal((24840, 87)))
    W = pd.DataFrame(rng.random((24840, 87)))
    ref = (W.values * (A.values - B.values)).sum()
    for _ in range(100):
        assert np.isclose((W * (A - B)).values.sum(), ref)
