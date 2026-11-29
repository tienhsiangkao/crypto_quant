"""Daily cross-sectional spot panel (dates x symbols matrices) with BTC-beta residuals.

Price at day d = close of the 1h bar opening at d-1h (i.e. the 00:00 UTC price).
Point-in-time universe at d: age >= 60 days since the start of the symbol's *current contiguous*
trading run (a gap > 7 days resets the age: handles relaunches such as LUNA 2.0), trailing-30d mean
daily quote volume rank <= TOP_N, price present at d.
Residual returns: eps_{i,d} = r_{i,d} - beta_{i,d-1} * r_{BTC,d}, beta from trailing 60-day daily
regression (shifted one day: known before d). BTC itself is excluded from the cross-section.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.data.store import HOLD, PROC

STABLE = {"USDCUSDT", "BUSDUSDT", "TUSDUSDT", "FDUSDUSDT", "DAIUSDT", "USDPUSDT"}


def build(include_holdout=False, top_n=50):
    px, qv = {}, {}
    for p in sorted(PROC.glob("spot_*_1h.parquet")):
        s = p.name.split("_")[1]
        if s in STABLE:
            continue
        k = pd.read_parquet(p)
        if include_holdout and (HOLD / p.name).exists():
            k = pd.concat([k, pd.read_parquet(HOLD / p.name)])
        c = k.close.copy()
        c.index = c.index + pd.Timedelta(hours=1)
        px[s] = c[c.index.hour == 0]
        v = k.quote_volume.resample("1D").sum(min_count=1)
        v.index = v.index + pd.Timedelta(days=1)
        qv[s] = v
    P = pd.DataFrame(px).sort_index()
    P = P.asfreq("1D")
    QV = pd.DataFrame(qv).reindex(P.index)
    # contiguous-run age (gap > 7 days resets)
    present = P.notna()
    age = pd.DataFrame(0, index=P.index, columns=P.columns)
    for s in P.columns:
        a, run_age, gap = present[s].values, 0, 99
        out = np.zeros(len(a), int)
        for i, ok in enumerate(a):
            if ok:
                run_age = run_age + 1 if gap <= 7 else 1
                gap = 0
            else:
                gap += 1
            out[i] = run_age if ok else 0
        age[s] = out
    R = np.log(P).diff()
    R[age <= 1] = np.nan  # no return across a relaunch / first day
    qv30 = QV.rolling(30, min_periods=20).mean()
    elig = (age >= 60) & P.notna() & qv30.notna()
    rank = qv30.where(elig).rank(axis=1, ascending=False)
    U = elig & (rank <= top_n)
    rb = R["BTCUSDT"]
    cov = R.rolling(60, min_periods=40).cov(rb)
    beta = cov.div(rb.rolling(60, min_periods=40).var(), axis=0).shift(1)
    E = R - beta.mul(rb, axis=0)
    U["BTCUSDT"] = False
    return dict(P=P, R=R, E=E, beta=beta, U=U, qv30=qv30)
