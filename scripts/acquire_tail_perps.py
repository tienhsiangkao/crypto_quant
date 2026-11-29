"""Acquire USD-M perp 1h klines + funding for spot-universe coins that have a perp (map in
data/manifests/spot_perp_map_2026-11-29.json). Idempotent."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.data.binance_archive import fetch_many, months  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
need = json.loads((ROOT / "data/manifests/spot_perp_map_2026-11-29.json").read_text())["need_download"]
jobs = []
for s in need:
    jobs += [("um", "klines", s, "1h", m) for m in months("2020-01", "2026-10")]
    jobs += [("um", "fundingRate", s, "-", m) for m in months("2020-01", "2026-10")]
print(len(need), "symbols", len(jobs), "jobs", flush=True)
print(fetch_many(jobs, workers=24), flush=True)
