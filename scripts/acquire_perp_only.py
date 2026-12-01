"""Acquire 1h klines + funding for the crypto perp-only USDT-M listings (H032) and build processed files
(holdout split by store.build_klines). Only the first 4 archive months of each perp are fetched (enough for
d0+62). First month from the public S3 listing of data.binance.vision. Idempotent."""
import json
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.data.binance_archive import fetch_many, months  # noqa: E402
from src.data.store import build_funding, build_klines  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
S3 = "https://s3.ap-northeast-1.amazonaws.com/data.binance.vision"
NS = {"s": "http://s3.amazonaws.com/doc/2006-03-01/"}
syms = json.loads((ROOT / "data/manifests/um_perps_2026-12-01.json").read_text())["crypto_perp_only"]


def first_month(sym):
    r = requests.get(S3, params={"prefix": f"data/futures/um/monthly/klines/{sym}/1h/"}, timeout=60,
                     headers={"User-Agent": "research-client/0.1"})
    keys = sorted(e.find("s:Key", NS).text for e in ET.fromstring(r.content).findall("s:Contents", NS))
    keys = [k for k in keys if k.endswith(".zip")]
    return keys[0].rsplit("-", 2)[-2] + "-" + keys[0].rsplit("-", 1)[-1][:2] if keys else None


firsts = {}
for s in syms:
    try:
        firsts[s] = first_month(s)
    except Exception as e:  # noqa: BLE001
        firsts[s] = None
        print("ERR", s, e, flush=True)
jobs = []
for s, m in firsts.items():
    if not m or m > "2026-10":
        continue
    y, mm = map(int, m.split("-"))
    end_y, end_m = (y + (mm + 2) // 12, (mm + 2) % 12 + 1)
    last = min(f"{end_y:04d}-{end_m:02d}", "2026-10")
    for mo in months(m, last):
        jobs += [("um", "klines", s, "1h", mo), ("um", "fundingRate", s, "-", mo)]
print(len(firsts), "symbols;", sum(v is not None for v in firsts.values()), "with monthly files;", len(jobs), "jobs", flush=True)
print(fetch_many(jobs, workers=16), flush=True)
qc = []
for s, m in firsts.items():
    if not m:
        continue
    try:
        qc.append(build_klines("um", s, "1h"))
        qc.append(build_funding(s))
    except Exception as e:  # noqa: BLE001
        qc.append({"symbol": s, "error": str(e)})
(ROOT / "data/manifests/qc_perp_only.json").write_text(json.dumps(dict(first_month=firsts, qc=qc), indent=1, default=str))
print(sum("error" in q for q in qc), "build errors", flush=True)
