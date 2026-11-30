"""Downloader for the Binance public data archive (https://data.binance.vision).

Raw zip files are preserved untouched under data/raw/binance/... and verified
against the archive's published SHA256 .CHECKSUM files. Every download is
appended to the provenance log data/manifests/downloads/YYYY-MM.jsonl, sharded by the data period's month
(the single downloads.jsonl reached 62 MB and was split on 2026-12-01; record order within a shard is kept).

Usage examples:
  python -m src.data.binance_archive spot klines BTCUSDT 1m 2017-08 2026-10
  python -m src.data.binance_archive um fundingRate BTCUSDT - 2019-09 2026-10
"""
from __future__ import annotations

import datetime as dt
import hashlib
import re
import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "binance"
MANIFEST_DIR = ROOT / "data" / "manifests" / "downloads"
BASE = "https://data.binance.vision/data"
_lock = threading.Lock()
_session = requests.Session()
_session.headers["User-Agent"] = "research-client/0.1"


def manifest_shard(rel: str) -> Path:
    """Shard of the download log for an archive path: by the YYYY-MM of the file's data period."""
    m = re.search(r"-(\d{4}-\d{2})(?:-\d{2})?\.zip$", rel)
    return MANIFEST_DIR / f"{m.group(1) if m else 'other'}.jsonl"


def months(start: str, end: str) -> list[str]:
    y, m = map(int, start.split("-"))
    ye, me = map(int, end.split("-"))
    out = []
    while (y, m) <= (ye, me):
        out.append(f"{y:04d}-{m:02d}")
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def days(start: str, end: str) -> list[str]:
    d0 = dt.date.fromisoformat(start)
    d1 = dt.date.fromisoformat(end)
    return [(d0 + dt.timedelta(i)).isoformat() for i in range((d1 - d0).days + 1)]


def remote_path(market: str, dtype: str, symbol: str, interval: str, period: str,
                freq: str = "monthly") -> tuple[str, Path]:
    """market: spot | um | cm ; dtype: klines, aggTrades, fundingRate, metrics, premiumIndexKlines ..."""
    mk = "spot" if market == "spot" else f"futures/{market}"
    if interval and interval != "-":
        rel = f"{mk}/{freq}/{dtype}/{symbol}/{interval}/{symbol}-{interval}-{period}.zip"
    else:
        rel = f"{mk}/{freq}/{dtype}/{symbol}/{symbol}-{dtype}-{period}.zip"
    return f"{BASE}/{rel}", RAW / rel


def _get(url: str, tries: int = 4) -> requests.Response | None:
    for k in range(tries):
        try:
            r = _session.get(url, timeout=60)
            if r.status_code == 404:
                return None
            r.raise_for_status()
            return r
        except requests.RequestException:
            time.sleep(1.5 * (k + 1))
    raise RuntimeError(f"failed: {url}")


def fetch(market, dtype, symbol, interval, period, freq="monthly", verify=True) -> str:
    url, dest = remote_path(market, dtype, symbol, interval, period, freq)
    if dest.exists() and dest.stat().st_size > 0:
        return "cached"
    r = _get(url)
    if r is None:
        return "missing"
    blob = r.content
    sha = hashlib.sha256(blob).hexdigest()
    status = "ok"
    if verify:
        c = _get(url + ".CHECKSUM")
        if c is not None:
            expected = c.text.split()[0].strip()
            if expected != sha:
                return "checksum_mismatch"
        else:
            status = "ok_nochecksum"
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".part")
    tmp.write_bytes(blob)
    tmp.replace(dest)
    rec = dict(url=url, path=str(dest.relative_to(ROOT)), sha256=sha, bytes=len(blob),
               fetched_utc=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
               status=status)
    with _lock:
        shard = manifest_shard(rec["path"])
        shard.parent.mkdir(parents=True, exist_ok=True)
        with shard.open("a") as f:
            f.write(json.dumps(rec) + "\n")
    return status


def latest_complete_day(checks, today=None, max_back=3) -> dt.date:
    """Latest as-of day D (<= today, UTC) such that the daily archive file for D-1 exists for every
    (market, dtype, symbol, interval) in `checks`. Binance publishes a day's files some hours after it ends."""
    today = today or dt.datetime.now(dt.timezone.utc).date()
    for k in range(max_back + 1):
        D = today - dt.timedelta(days=k)
        prev = (D - dt.timedelta(days=1)).isoformat()
        if all(fetch(m, t, s, i, prev, "daily") != "missing" for m, t, s, i in checks):
            return D
    raise RuntimeError(f"no complete daily files in the last {max_back} days")


def fetch_many(jobs: list[tuple], workers: int = 12) -> dict:
    stats: dict[str, int] = {}
    with ThreadPoolExecutor(workers) as ex:
        futs = {ex.submit(fetch, *j): j for j in jobs}
        for f in as_completed(futs):
            try:
                s = f.result()
            except Exception as e:  # noqa: BLE001
                s = "error"
                print("ERR", futs[f], e, file=sys.stderr)
            stats[s] = stats.get(s, 0) + 1
    return stats


if __name__ == "__main__":
    market, dtype, symbol, interval, start, end = sys.argv[1:7]
    jobs = [(market, dtype, symbol, interval, p) for p in months(start, end)]
    print(symbol, dtype, interval, fetch_many(jobs))
