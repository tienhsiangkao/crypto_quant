"""Acquire 1h klines for the US-stock/ETF USDT-M perps (H036) and build processed files (all land in
data/holdout, since these perps start in 2026). Idempotent."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.data.binance_archive import fetch_many, months  # noqa: E402
from src.data.store import build_klines  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
syms = json.loads((ROOT / "data/manifests/um_perps_2026-12-01.json").read_text())["us_equity_etf_perps"]
jobs = [("um", "klines", s, "1h", m) for s in syms for m in months("2025-12", "2026-10")]
print(len(syms), "symbols", len(jobs), "jobs", fetch_many(jobs, workers=16), flush=True)
qc = []
for s in syms:
    try:
        qc.append(build_klines("um", s, "1h"))
    except Exception as e:  # noqa: BLE001
        qc.append({"symbol": s, "error": str(e)})
(ROOT / "data/manifests/qc_us_equity_perps.json").write_text(json.dumps(qc, indent=1, default=str))
print(sum("error" in q for q in qc), "errors;", sum(q.get("rows", 0) == 0 for q in qc), "empty", flush=True)
