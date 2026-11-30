"""Acquire Binance spot aggTrades (monthly), verify SHA256, aggregate to per-minute flow features.

Retention policy (owner approved ~50 GB, 2026-11-29): keep raw zips for ETHUSDT 2018-2024 and
BTCUSDT 2018-2020, 2023-2024; BTCUSDT 2021-2022 are processed then deleted (URL + SHA256 remain in
data/manifests/downloads/YYYY-MM.jsonl and aggtrades_retention.jsonl, so they are exactly re-downloadable).
Raw retention also stops whenever free disk < 12 GB.
Holdout months (>= 2025-01) are not processed here.

Per-minute features (UTC minute of transact time):
  n, vwap, last, buy_not, sell_not (USD notional by aggressor), q_base (aggressor-signed base qty),
  q_small/q_mid/q_large (signed USD notional for trades < $10k, $10k-100k, >= $100k), max_not.
Output: data/processed/aggtrades/{SYM}/{SYM}-{YYYY-MM}.parquet
Usage: python scripts/acquire_aggtrades.py [SYM-YYYY-MM ...]   (default: full plan)
"""
import datetime as dt
import io
import json
import shutil
import sys
import zipfile
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.data.binance_archive import fetch, months, remote_path  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/processed/aggtrades"
RET = ROOT / "data/manifests/aggtrades_retention.jsonl"
COLS = ["agg_id", "price", "qty", "first_id", "last_id", "ts", "is_buyer_maker", "is_best_match"]
STREAM_ONLY = {("BTCUSDT", y) for y in (2021, 2022)}
MIN_FREE_GB = 12


def process(sym, ym):
    out = OUT / sym / f"{sym}-{ym}.parquet"
    if out.exists():
        return "exists"
    st = fetch("spot", "aggTrades", sym, "-", ym)
    if st not in ("ok", "cached", "ok_nochecksum"):
        return st
    _, path = remote_path("spot", "aggTrades", sym, "-", ym)
    with zipfile.ZipFile(path) as z:
        raw = z.read(z.namelist()[0])
    first = raw[:100].split(b"\n")[0]
    has_header = first[:1].isalpha()
    df = pl.read_csv(io.BytesIO(raw), has_header=has_header, new_columns=COLS,
                     schema_overrides={"price": pl.Float64, "qty": pl.Float64, "ts": pl.Int64})
    del raw
    df = df.with_columns(
        pl.when(pl.col("ts") > 10**14).then(pl.col("ts") // 1000).otherwise(pl.col("ts")).alias("ms"),
        (pl.col("price") * pl.col("qty")).alias("notional"),
        pl.when(pl.col("is_buyer_maker").cast(pl.Utf8).str.to_lowercase() == "true").then(-1).otherwise(1).alias("sgn"),
    ).with_columns((pl.col("ms") // 60000 * 60000).alias("minute"))
    agg = df.group_by("minute").agg(
        pl.len().alias("n"),
        ((pl.col("price") * pl.col("qty")).sum() / pl.col("qty").sum()).alias("vwap"),
        pl.col("price").sort_by("ms").last().alias("last"),
        pl.col("notional").filter(pl.col("sgn") == 1).sum().alias("buy_not"),
        pl.col("notional").filter(pl.col("sgn") == -1).sum().alias("sell_not"),
        (pl.col("qty") * pl.col("sgn")).sum().alias("q_base"),
        (pl.col("notional") * pl.col("sgn")).filter(pl.col("notional") < 1e4).sum().alias("q_small"),
        (pl.col("notional") * pl.col("sgn")).filter((pl.col("notional") >= 1e4) & (pl.col("notional") < 1e5)).sum().alias("q_mid"),
        (pl.col("notional") * pl.col("sgn")).filter(pl.col("notional") >= 1e5).sum().alias("q_large"),
        pl.col("notional").max().alias("max_not"),
    ).sort("minute").with_columns(pl.from_epoch("minute", time_unit="ms").dt.replace_time_zone("UTC").alias("time"))
    out.parent.mkdir(parents=True, exist_ok=True)
    agg.drop("minute").write_parquet(out, compression="zstd")
    n_rows = df.height
    del df
    free_gb = shutil.disk_usage(ROOT).free / 1e9
    keep = (sym, int(ym[:4])) not in STREAM_ONLY and free_gb >= MIN_FREE_GB
    size = path.stat().st_size
    if not keep:
        path.unlink()
    with RET.open("a") as f:
        f.write(json.dumps(dict(sym=sym, month=ym, raw_rows=n_rows, raw_bytes=size, raw_retained=keep,
                                free_gb_after=round(free_gb, 1), utc=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"))) + "\n")
    return "processed" + ("" if keep else "+deleted")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        jobs = [(a.split("-")[0], "-".join(a.split("-")[1:])) for a in sys.argv[1:]]
    else:
        jobs = [(s, m) for s in ("ETHUSDT", "BTCUSDT") for m in months("2018-01", "2024-12")]
    from concurrent.futures import ThreadPoolExecutor

    def _one(job):
        sym, ym = job
        try:
            return sym, ym, process(sym, ym)
        except Exception as e:  # noqa: BLE001
            return sym, ym, "ERROR " + repr(e)

    with ThreadPoolExecutor(4) as ex:  # 4 months in parallel (RAM ~5 GB per large BTC month)
        for sym, ym, st in ex.map(_one, jobs):
            print(sym, ym, st, flush=True)
