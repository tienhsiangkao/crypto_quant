"""Download DefiLlama hacks + protocol list and map hacks to Binance USDT spot tokens (H115).

Raw JSON -> data/raw/defillama/hacks/; events -> data/raw/defillama/hacks/hack_events.csv (base, date, amount, name, classification).
"""
import datetime as dt
import hashlib
import json
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/defillama/hacks"
H = {"User-Agent": "research-client/0.1"}
EXCL = {"USDT", "USDC", "DAI", "BUSD", "TUSD", "FDUSD", "USDP", "WBTC", "WETH", "WBNB", "STETH", "FRAX", "LUSD", "SUSD"}


def get(url, name):
    r = requests.get(url, timeout=120, headers=H)
    r.raise_for_status()
    (RAW / name).write_bytes(r.content)
    with (ROOT / "data/manifests/downloads/other.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(dict(url=url, path=str((RAW / name).relative_to(ROOT)), sha256=hashlib.sha256(r.content).hexdigest(),
                                bytes=len(r.content), fetched_utc=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                                status="ok")) + "\n")
    return r.json()


if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    hacks = get("https://api.llama.fi/hacks", "hacks.json")
    protos = get("https://api.llama.fi/protocols", "protocols.json")
    sym = {}
    for p in protos:
        s = (p.get("symbol") or "").upper()
        if s and s != "-":
            sym[str(p.get("id"))] = s
            if p.get("parentProtocol"):
                sym.setdefault(str(p["parentProtocol"]), s)
    bases = {f.name.split("_")[1][:-4] for d in ("processed", "holdout") for f in (ROOT / "data" / d).glob("spot_*USDT_1h.parquet")}
    rows, unmapped = [], 0
    for h in hacks:
        s = sym.get(str(h.get("defillamaId") or ""))
        if not s:
            unmapped += 1
            continue
        if s in EXCL or s not in bases or (h.get("amount") or 0) < 1e6:
            continue
        rows.append(dict(base=s, date=pd.Timestamp(int(h["date"]), unit="s", tz="UTC").normalize().date().isoformat(),
                         amount=float(h["amount"]), name=h.get("name"), classification=h.get("classification"),
                         target=h.get("targetType")))
    D = pd.DataFrame(rows).sort_values(["date", "base"]).drop_duplicates(["base", "date"])
    D.to_csv(RAW / "hack_events.csv", index=False)
    print(len(hacks), "hacks;", unmapped, "without a protocol symbol;", len(D), "events on Binance USDT tokens (>= $1M)")
    print(D.groupby(D.date.str[:4]).size().to_dict())
