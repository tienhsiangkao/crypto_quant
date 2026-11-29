"""Acquire USD-M futures `metrics` (5-min open interest, long/short ratios, taker ratio), daily files.
Usage: python scripts/acquire_metrics.py core|alts
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.data.binance_archive import days, fetch_many  # noqa: E402

START, END = "2020-09-01", "2026-10-31"
CORE = ["BTCUSDT", "ETHUSDT"]
ALTS = ["SOLUSDT", "XRPUSDT", "DOGEUSDT", "ADAUSDT", "BNBUSDT", "LINKUSDT", "AVAXUSDT", "DOTUSDT",
        "LTCUSDT", "BCHUSDT", "ETCUSDT", "MATICUSDT", "ATOMUSDT", "FILUSDT", "NEARUSDT", "TRXUSDT",
        "UNIUSDT", "AAVEUSDT", "SANDUSDT", "AXSUSDT"]
syms = CORE if sys.argv[1] == "core" else ALTS
jobs = [("um", "metrics", s, "-", d, "daily") for s in syms for d in days(START, END)]
print(len(jobs), "jobs", flush=True)
print(fetch_many(jobs, workers=24), flush=True)
