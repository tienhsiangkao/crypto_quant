"""Point-in-time daily perp panel (USD-M) at 00:00 UTC.

For each symbol/day t (00:00 UTC, immediately after the 00:00 funding settlement):
  px      perp price at t (close of the 1h bar that opens at t-1h)
  f24     sum of funding settlements in (t-24h, t]  (rates are published before settlement)
  qv30    trailing 30-day mean daily quote volume (USD), through t
  age     days since first perp bar
  r_fwd_h log price return t -> t+h days;  fund_fwd_h  sum of funding in (t, t+h days]
  r_past7 log return t-7d -> t
Universe membership at t: age >= 30d and qv30 rank <= N among eligible symbols (point-in-time).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from src.data.store import HOLD, PROC


def build_panel(include_holdout: bool = False, horizons=(1, 3, 7), symbols: str = "original") -> pd.DataFrame:
    """symbols='original' = the 87 session-1 perps (frozen H004); 'all' = incl. 374 tail perps."""
    from src.data.xs_panel import ORIGINAL
    rows = []
    syms = sorted(p.name.split("_")[1] for p in PROC.glob("um_*_1h.parquet"))
    if symbols == "original":
        syms = [s for s in syms if s in ORIGINAL]
    for s in syms:
        k = pd.read_parquet(PROC / f"um_{s}_1h.parquet")
        fpath = PROC / f"um_{s}_funding.parquet"
        if not fpath.exists():
            continue
        f = pd.read_parquet(fpath).funding_rate
        if include_holdout and (HOLD / f"um_{s}_1h.parquet").exists():
            k = pd.concat([k, pd.read_parquet(HOLD / f"um_{s}_1h.parquet")])
            if (HOLD / f"um_{s}_funding.parquet").exists():
                f = pd.concat([f, pd.read_parquet(HOLD / f"um_{s}_funding.parquet").funding_rate])
        # price at t = close of bar opening at t-1h  -> index shift by +1h
        px = k.close.copy()
        px.index = px.index + pd.Timedelta(hours=1)
        px = px[px.index.hour == 0].dropna()
        qv = k.quote_volume.resample("1D").sum(min_count=1)
        qv.index = qv.index + pd.Timedelta(days=1)  # volume of day d known at 00:00 of d+1
        qv30 = qv.rolling(30, min_periods=20).mean()
        f.index = f.index.floor("h")
        fd = f.groupby(f.index.ceil("1D")).sum()  # settlements in (d-1, d] -> labelled d
        d = pd.DataFrame({"px": px})
        d["f24"] = fd.reindex(d.index)
        d["qv30"] = qv30.reindex(d.index)
        d["age"] = (d.index - k.index[0]).days
        lp = np.log(d.px)
        d["r_past7"] = lp - lp.shift(7)
        d["r_past1"] = lp - lp.shift(1)
        fcum = fd.reindex(d.index).fillna(0).cumsum()
        for h in horizons:
            d[f"r_fwd_{h}"] = lp.shift(-h) - lp
            d[f"fund_fwd_{h}"] = fcum.shift(-h) - fcum
        d["symbol"] = s
        rows.append(d)
    P = pd.concat(rows).reset_index().rename(columns={"index": "date"})
    P = P.rename(columns={P.columns[0]: "date"})
    return P


def universe(P: pd.DataFrame, top_n: int = 40, min_age: int = 30, rank_min: int = 1) -> pd.DataFrame:
    e = P[(P.age >= min_age) & P.qv30.notna() & P.f24.notna() & (P.qv30 > 0)].copy()
    e["vrank"] = e.groupby("date").qv30.rank(ascending=False)
    return e[(e.vrank <= top_n) & (e.vrank >= rank_min)]
