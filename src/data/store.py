"""Raw archive zips -> validated parquet, with physical holdout separation.

Sample-split protocol (see research/PROTOCOL.md):
  DISCOVERY   : start      .. 2022-12-31
  VALIDATION  : 2023-01-01 .. 2024-12-31
  HOLDOUT     : 2025-01-01 .. 2026-10-31   (frozen; stored only under data/holdout/)

`load()` returns discovery+validation only. Reading the holdout requires
`load_holdout(reason=...)`, which appends an audit line to
data/manifests/holdout_access.log. Every access is a spend of the holdout.
"""
from __future__ import annotations

import datetime as dt
import io
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "binance"
PROC = ROOT / "data" / "processed"
HOLD = ROOT / "data" / "holdout"
LOG = ROOT / "data" / "manifests" / "holdout_access.log"

DISCOVERY_END = pd.Timestamp("2023-01-01", tz="UTC")
VALIDATION_END = pd.Timestamp("2025-01-01", tz="UTC")
HOLDOUT_START = VALIDATION_END

KCOLS = ["open_time", "open", "high", "low", "close", "volume", "close_time",
         "quote_volume", "n_trades", "taker_buy_base", "taker_buy_quote", "ignore"]


def _read_zip_csv(p: Path, names) -> pd.DataFrame:
    with zipfile.ZipFile(p) as z:
        raw = z.read(z.namelist()[0])
    first = raw[:200].split(b"\n")[0]
    header = 0 if first[:1].isalpha() else None
    df = pd.read_csv(io.BytesIO(raw), header=header)
    if header is None:
        df.columns = names[: df.shape[1]]
    return df


def _to_utc(ts: pd.Series) -> pd.Series:
    ts = ts.astype("int64")
    # Binance spot switched to microsecond timestamps on 2025-01-01.
    us = ts > 10**14
    ms = np.where(us, ts // 1000, ts)
    return pd.to_datetime(ms, unit="ms", utc=True)


def build_klines(market: str, symbol: str, interval: str) -> dict:
    mk = "spot" if market == "spot" else f"futures/{market}"
    d = RAW / mk / "monthly" / "klines" / symbol / interval
    files = sorted(d.glob("*.zip"))
    if not files:
        return {"symbol": symbol, "rows": 0}
    parts = []
    for f in files:
        df = _read_zip_csv(f, KCOLS)
        df.columns = KCOLS[: df.shape[1]]
        parts.append(df)
    df = pd.concat(parts, ignore_index=True)
    df["open_time"] = _to_utc(df["open_time"])
    df = df.drop(columns=[c for c in ("close_time", "ignore") if c in df])
    for c in ["open", "high", "low", "close", "volume", "quote_volume", "taker_buy_base", "taker_buy_quote"]:
        df[c] = df[c].astype("float64")
    df["n_trades"] = df["n_trades"].astype("int64")
    n_raw = len(df)
    df = df.drop_duplicates("open_time").sort_values("open_time").set_index("open_time")
    step = pd.Timedelta(interval.replace("m", "min"))
    full = pd.date_range(df.index[0], df.index[-1], freq=step)
    qc = dict(symbol=symbol, market=market, interval=interval, rows=len(df), dup=n_raw - len(df),
              first=str(df.index[0]), last=str(df.index[-1]), missing=int(len(full) - len(df)),
              bad_ohlc=int(((df.high < df[["open", "close"]].max(axis=1)) |
                            (df.low > df[["open", "close"]].min(axis=1)) | (df.low <= 0)).sum()),
              zero_vol=int((df.volume == 0).sum()))
    df = df.reindex(full)  # explicit NaN rows for missing bars (never forward-filled here)
    df.index.name = "open_time"
    name = f"{market}_{symbol}_{interval}.parquet"
    for dest, sub in ((PROC, df[df.index < HOLDOUT_START]), (HOLD, df[df.index >= HOLDOUT_START])):
        dest.mkdir(parents=True, exist_ok=True)
        if len(sub):
            sub.to_parquet(dest / name, compression="zstd")
    return qc


def build_funding(symbol: str) -> dict:
    d = RAW / "futures/um/monthly/fundingRate" / symbol
    files = sorted(d.glob("*.zip"))
    if not files:
        return {"symbol": symbol, "rows": 0}
    df = pd.concat([_read_zip_csv(f, ["calc_time", "funding_interval_hours", "last_funding_rate"]) for f in files])
    df.columns = ["calc_time", "funding_interval_hours", "funding_rate"][: df.shape[1]]
    df["time"] = _to_utc(df["calc_time"])
    df = df.drop_duplicates("time").sort_values("time").set_index("time")[["funding_interval_hours", "funding_rate"]]
    name = f"um_{symbol}_funding.parquet"
    for dest, sub in ((PROC, df[df.index < HOLDOUT_START]), (HOLD, df[df.index >= HOLDOUT_START])):
        if len(sub):
            sub.to_parquet(dest / name, compression="zstd")
    return dict(symbol=symbol, rows=len(df), first=str(df.index[0]), last=str(df.index[-1]))


MCOLS = ["create_time", "symbol", "oi", "oi_value", "top_ls_count", "top_ls_pos", "ls_count", "taker_ls_vol"]


def build_metrics(symbol: str) -> dict:
    """5-min open interest & ratio metrics (daily archive files) -> um_{symbol}_metrics.parquet."""
    files = sorted((RAW / "futures/um/daily/metrics" / symbol).glob("*.zip"))
    if not files:
        return {"symbol": symbol, "rows": 0}
    df = pd.concat([_read_zip_csv(f, MCOLS) for f in files], ignore_index=True)
    df.columns = MCOLS[: df.shape[1]]
    raw_times = pd.to_datetime(df["create_time"], utc=True)
    n_offgrid = int((raw_times != raw_times.dt.floor("5min")).sum())
    df["time"] = raw_times.dt.floor("5min")  # some snapshots carry second-level offsets
    df = (df.drop(columns=["create_time", "symbol"]).sort_values("time")
          .drop_duplicates("time", keep="last").set_index("time"))
    df = df.apply(pd.to_numeric, errors="coerce")
    n_bad = int((df.oi <= 0).sum())
    df.loc[df.oi <= 0, ["oi", "oi_value"]] = np.nan  # zero OI snapshots are recording errors
    full = pd.date_range(df.index[0].floor("5min"), df.index[-1], freq="5min")
    qc = dict(symbol=symbol, rows=len(df), first=str(df.index[0]), last=str(df.index[-1]),
              missing_5min=int(len(full) - len(df.index.floor("5min").unique())),
              offgrid_snapped=n_offgrid, oi_nonpositive_set_nan=n_bad)
    name = f"um_{symbol}_metrics.parquet"
    for dest, sub in ((PROC, df[df.index < HOLDOUT_START]), (HOLD, df[df.index >= HOLDOUT_START])):
        if len(sub):
            sub.to_parquet(dest / name, compression="zstd")
    return qc


def load(market: str, symbol: str, interval: str, until: str | None = None) -> pd.DataFrame:
    """Discovery+validation data. `until='discovery'` truncates at DISCOVERY_END."""
    df = pd.read_parquet(PROC / f"{market}_{symbol}_{interval}.parquet")
    if until == "discovery":
        df = df[df.index < DISCOVERY_END]
    return df


def load_through_holdout(market: str, symbol: str, interval: str, reason: str) -> pd.DataFrame:
    """Processed + holdout concatenated (for warm-up continuity). Logged as a holdout access."""
    return pd.concat([load(market, symbol, interval), load_holdout(market, symbol, interval, reason)])


def load_funding(symbol: str, holdout_reason: str | None = None) -> pd.Series:
    f = pd.read_parquet(PROC / f"um_{symbol}_funding.parquet").funding_rate
    if holdout_reason:
        with LOG.open("a") as fh:
            fh.write(f"{dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')}\tum_{symbol}_funding\t{holdout_reason}\n")
        f = pd.concat([f, pd.read_parquet(HOLD / f"um_{symbol}_funding.parquet").funding_rate])
    return f


def load_holdout(market: str, symbol: str, interval: str, reason: str) -> pd.DataFrame:
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a") as f:
        f.write(f"{dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')}\t{market}_{symbol}_{interval}\t{reason}\n")
    return pd.read_parquet(HOLD / f"{market}_{symbol}_{interval}.parquet")
