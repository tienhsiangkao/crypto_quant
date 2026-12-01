"""Download DefiLlama stablecoin circulating-supply history (public, no key) for H061 and split it by partition.
raw JSON -> data/raw/defillama/; parquet -> data/processed (<= 2024-12-31), data/holdout (2025-01-01..2026-10-31),
data/prospective (>= 2026-11-01). Provenance appended to data/manifests/downloads/other.jsonl."""
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
SRC = {"all": "https://stablecoins.llama.fi/stablecoincharts/all", "usdt": "https://stablecoins.llama.fi/stablecoincharts/all?stablecoin=1",
       "usdc": "https://stablecoins.llama.fi/stablecoincharts/all?stablecoin=2"}

if __name__ == "__main__":
    out = {}
    for k, u in SRC.items():
        for _ in range(4):
            try:
                r = requests.get(u, timeout=90, headers={"User-Agent": "research-client/0.1"}); r.raise_for_status(); break
            except requests.RequestException as e:
                print("retry", k, e, file=sys.stderr)
        blob = r.content
        raw = ROOT / f"data/raw/defillama/stablecoincharts_{k}_{dt.date.today()}.json"
        raw.parent.mkdir(parents=True, exist_ok=True)
        raw.write_bytes(blob)
        with (ROOT / "data/manifests/downloads/other.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(dict(url=u, path=str(raw.relative_to(ROOT)), sha256=hashlib.sha256(blob).hexdigest(), bytes=len(blob),
                                    fetched_utc=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), status="ok")) + "\n")
        J = r.json()
        out[k] = pd.Series({pd.Timestamp(int(x["date"]), unit="s", tz="UTC"): float(x["totalCirculatingUSD"].get("peggedUSD", float("nan"))) for x in J})
    D = pd.DataFrame(out).sort_index()
    D.index.name = "date"
    D[D.index <= "2024-12-31"].to_parquet(ROOT / "data/processed/stablecoin_supply_daily.parquet")
    D[(D.index >= "2025-01-01") & (D.index <= "2026-10-31")].to_parquet(ROOT / "data/holdout/stablecoin_supply_daily.parquet")
    D[D.index >= "2026-11-01"].to_parquet(ROOT / "data/prospective/stablecoin_supply_daily.parquet")
    p = D[D.index <= "2024-12-31"]
    print("processed rows", len(p), p.index[0].date(), p.index[-1].date(), "| holdout/prospective rows written, not inspected")
