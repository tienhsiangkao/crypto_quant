"""Build processed parquet for universe 1h spot, perp 1h/1m klines, premium index and funding."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.data.store import build_klines, build_funding, RAW, ROOT

qc = []
for d in sorted((RAW / "spot/monthly/klines").iterdir()):
    if (d / "1h").exists():
        qc.append(build_klines("spot", d.name, "1h"))
for d in sorted((RAW / "futures/um/monthly/klines").iterdir()):
    for iv in ("1h", "1m"):
        if (d / iv).exists():
            qc.append(build_klines("um", d.name, iv))
for d in sorted((RAW / "futures/um/monthly/fundingRate").iterdir()):
    qc.append(build_funding(d.name))
(ROOT / "data/manifests/qc_processed.json").write_text(json.dumps(qc, indent=1))
print(len(qc), "datasets")
