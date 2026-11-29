"""Crypto Quant Lab research package.

NUMERICAL SAFETY (incident 2026-11-29, see RESEARCH_STATE §8):
numexpr 2.14.1 (16 threads) running against numpy 2.4.4 in this environment intermittently returns
WRONG results for pandas arithmetic on frames with >= 1e6 elements (~1 failure per few hundred ops,
varying across processes). pandas routes such ops to numexpr automatically. We therefore disable
pandas' numexpr and bottleneck acceleration for every process that imports `src`.
"""
import pandas as _pd

_pd.set_option("compute.use_numexpr", False)
_pd.set_option("compute.use_bottleneck", False)
