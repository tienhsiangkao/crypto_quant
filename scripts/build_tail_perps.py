"""Build processed USD-M 1h klines + funding for the tail perps listed in the spot->perp map."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.data.store import ROOT, build_funding, build_klines  # noqa: E402

need = json.loads((ROOT / "data/manifests/spot_perp_map_2026-11-29.json").read_text())["need_download"]
qc = []
for s in need:
    try:
        qc.append(build_klines("um", s, "1h"))
        qc.append(build_funding(s))
    except Exception as e:  # noqa: BLE001
        qc.append({"symbol": s, "error": str(e)})
(ROOT / "data/manifests/qc_tail_perps.json").write_text(json.dumps(qc, indent=1, default=str))
print(len(need), "symbols;", sum("error" in q for q in qc), "errors;", sum(q.get("rows", 0) == 0 for q in qc), "empty")
