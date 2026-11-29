"""Reconstruct taker orders from retained raw aggTrades and aggregate to per-minute flow by ORDER size.

Order = aggTrades sharing (transact timestamp in ms, side). Output per minute:
  last, n_orders, Q_small/Q_mid/Q_large = aggressor-signed order notional in $M (orders < $10k,
  $10k-100k, >= $100k), n_large, multi_fill_share (share of aggTrades in multi-fill orders).
Output: data/processed/orders/{SYM}/{SYM}-{YYYY-MM}.parquet
Usage: python scripts/build_orders.py SYM:YYYY-MM:YYYY-MM [...]
"""
import io
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.data.binance_archive import months, remote_path  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/processed/orders"
COLS = ["agg_id", "price", "qty", "first_id", "last_id", "ts", "is_buyer_maker", "is_best_match"]


def _read_chunks(path, block=256 << 20):
    """Stream the zipped CSV in Arrow record batches (bounded memory)."""
    import pyarrow.csv as pacsv
    with zipfile.ZipFile(path) as z:
        name = z.namelist()[0]
        with z.open(name) as fh:
            has_header = fh.read(1).isalpha()
        with z.open(name) as fh:
            ro = pacsv.ReadOptions(block_size=block, column_names=None if has_header else COLS,
                                   skip_rows=1 if has_header else 0, autogenerate_column_names=False)
            if has_header:
                ro = pacsv.ReadOptions(block_size=block, column_names=COLS, skip_rows=1)
            co = pacsv.ConvertOptions(column_types={"price": "float64", "qty": "float64", "ts": "int64", "agg_id": "int64"})
            for batch in pacsv.open_csv(fh, read_options=ro, convert_options=co):
                yield pl.from_arrow(batch)


def build_streaming(sym, ym):
    """Same output as build(), computed chunk-by-chunk; partial sums are re-aggregated (exact)."""
    out = OUT / sym / f"{sym}-{ym}.parquet"
    if out.exists():
        return "exists"
    _, path = remote_path("spot", "aggTrades", sym, "-", ym)
    if not path.exists():
        return "raw missing"
    parts, lasts, n_agg = [], [], 0
    for df in _read_chunks(path):
        n_agg += df.height
        df = df.with_columns(
            pl.when(pl.col("ts") > 10**14).then(pl.col("ts") // 1000).otherwise(pl.col("ts")).alias("ms"),
            pl.when(pl.col("is_buyer_maker").cast(pl.Utf8).str.to_lowercase() == "true").then(-1).otherwise(1).alias("sgn"),
            (pl.col("price") * pl.col("qty")).alias("notional"))
        parts.append(df.group_by(["ms", "sgn"]).agg(pl.col("notional").sum().alias("not"), pl.len().alias("k")))
        lasts.append(df.with_columns((pl.col("ms") // 60000).alias("m")).group_by("m").agg(
            pl.col("agg_id").max().alias("aid"), pl.col("price").sort_by("agg_id").last().alias("last")))
    orders = pl.concat(parts).group_by(["ms", "sgn"]).agg(pl.col("not").sum(), pl.col("k").sum())
    lastpx = pl.concat(lasts).sort("aid").group_by("m").agg(pl.col("last").last())
    orders = orders.with_columns((pl.col("ms") // 60000).alias("m"), (pl.col("not") * pl.col("sgn") / 1e6).alias("q"))
    agg = orders.group_by("m").agg(
        pl.len().alias("n_orders"),
        pl.col("q").filter(pl.col("not") < 1e4).sum().alias("Q_small"),
        pl.col("q").filter((pl.col("not") >= 1e4) & (pl.col("not") < 1e5)).sum().alias("Q_mid"),
        pl.col("q").filter(pl.col("not") >= 1e5).sum().alias("Q_large"),
        (pl.col("not") >= 1e5).sum().alias("n_large"),
        (pl.col("k").filter(pl.col("k") > 1).sum() / pl.col("k").sum()).alias("multi_fill_share"),
    ).join(lastpx, on="m").sort("m")
    agg = agg.with_columns(pl.from_epoch(pl.col("m") * 60000, time_unit="ms").dt.replace_time_zone("UTC").alias("time")).drop("m")
    out.parent.mkdir(parents=True, exist_ok=True)
    agg.write_parquet(out, compression="zstd")
    return f"ok(stream) aggTrades={n_agg} orders={orders.height}"


def build(sym, ym):
    out = OUT / sym / f"{sym}-{ym}.parquet"
    if out.exists():
        return "exists"
    _, path = remote_path("spot", "aggTrades", sym, "-", ym)
    if not path.exists():
        return "raw missing"
    with zipfile.ZipFile(path) as z:
        raw = z.read(z.namelist()[0])
    df = pl.read_csv(io.BytesIO(raw), has_header=raw[:1].isalpha(), new_columns=COLS,
                     schema_overrides={"price": pl.Float64, "qty": pl.Float64, "ts": pl.Int64})
    del raw
    df = df.with_columns(
        pl.when(pl.col("ts") > 10**14).then(pl.col("ts") // 1000).otherwise(pl.col("ts")).alias("ms"),
        pl.when(pl.col("is_buyer_maker").cast(pl.Utf8).str.to_lowercase() == "true").then(-1).otherwise(1).alias("sgn"),
        (pl.col("price") * pl.col("qty")).alias("notional"))
    orders = df.group_by(["ms", "sgn"]).agg(pl.col("notional").sum().alias("not"), pl.len().alias("k"),
                                           pl.col("agg_id").max().alias("last_id"))
    lastpx = df.sort("agg_id").with_columns((pl.col("ms") // 60000).alias("m")).group_by("m").agg(pl.col("price").last().alias("last"))
    n_agg = df.height
    del df
    orders = orders.with_columns((pl.col("ms") // 60000).alias("m"), (pl.col("not") * pl.col("sgn") / 1e6).alias("q"))
    agg = orders.group_by("m").agg(
        pl.len().alias("n_orders"),
        pl.col("q").filter(pl.col("not") < 1e4).sum().alias("Q_small"),
        pl.col("q").filter((pl.col("not") >= 1e4) & (pl.col("not") < 1e5)).sum().alias("Q_mid"),
        pl.col("q").filter(pl.col("not") >= 1e5).sum().alias("Q_large"),
        (pl.col("not") >= 1e5).sum().alias("n_large"),
        (pl.col("k").filter(pl.col("k") > 1).sum() / pl.col("k").sum()).alias("multi_fill_share"),
    ).join(lastpx, on="m").sort("m")
    agg = agg.with_columns(pl.from_epoch(pl.col("m") * 60000, time_unit="ms").dt.replace_time_zone("UTC").alias("time")).drop("m")
    out.parent.mkdir(parents=True, exist_ok=True)
    agg.write_parquet(out, compression="zstd")
    return f"ok aggTrades={n_agg} orders={orders.height}"


if __name__ == "__main__":
    jobs = []
    for spec in sys.argv[1:]:
        sym, a, b = spec.split(":")
        jobs += [(sym, m) for m in months(a, b)]

    import os

    def one(j):
        try:
            return j, (build_streaming(*j) if os.environ.get("ORDER_STREAM") else build(*j))
        except Exception as e:  # noqa: BLE001
            return j, "ERROR " + repr(e)

    import os
    with ThreadPoolExecutor(int(os.environ.get("ORDER_WORKERS", "3"))) as ex:
        for (sym, ym), st in ex.map(one, jobs):
            print(sym, ym, st, flush=True)
