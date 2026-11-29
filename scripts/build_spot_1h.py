"""Build processed spot 1h parquet for every downloaded symbol (idempotent; skips existing unless --force)."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.data.store import RAW, ROOT, PROC, build_klines  # noqa: E402

force = "--force" in sys.argv
qc = []
for d in sorted((RAW / "spot/monthly/klines").iterdir()):
    if (d / "1h").exists() and (force or not (PROC / f"spot_{d.name}_1h.parquet").exists()):
        try:
            qc.append(build_klines("spot", d.name, "1h"))
        except Exception as e:  # noqa: BLE001
            qc.append({"symbol": d.name, "error": str(e)})
(ROOT / "data/manifests/qc_spot_1h_longtail.json").write_text(json.dumps(qc, indent=1, default=str))
print(len(qc), "built;", sum("error" in q for q in qc), "errors")
