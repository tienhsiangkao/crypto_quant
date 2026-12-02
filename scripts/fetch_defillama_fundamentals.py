"""Download DefiLlama TVL and daily-fee histories for tokens in the Binance spot universe (public API, no key).

Matching: a Binance base symbol (e.g. AAVE from AAVEUSDT) is matched to DefiLlama protocols with the same `symbol` (category
CEX excluded) that carry a gecko_id; protocols sharing a gecko_id are one token (children summed). If several gecko_ids share a
symbol, the one with the largest current TVL is kept. Chains (L1 tokens) are matched on `tokenSymbol` (chain TVL only).
Raw JSON -> data/raw/defillama/fund/; tidy daily parquet split by partition (processed <= 2024-12-31, holdout 2025-01-01..
2026-10-31, prospective >= 2026-11-01). Provenance appended to data/manifests/downloads/other.jsonl. DefiLlama histories are the
current vintage (backfilled/revised), so they are not strictly point-in-time.
"""
import datetime as dt
import hashlib
import json
import re
import sys
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/defillama/fund"
H = {"User-Agent": "research-client/0.1"}
STABLE = {"USDC", "BUSD", "TUSD", "FDUSD", "DAI", "USDP", "USDT"}


def get(url, name):
    for i in range(5):
        try:
            r = requests.get(url, timeout=90, headers=H)
            if r.status_code in (400, 404):
                return None
            r.raise_for_status()
            break
        except requests.RequestException as e:
            print("retry", url, e, file=sys.stderr)
            time.sleep(3 * (i + 1))
    else:
        return None
    blob = r.content
    p = RAW / f"{re.sub(r'[^A-Za-z0-9_.-]', '_', name)}.json"
    p.write_bytes(blob)
    with (ROOT / "data/manifests/downloads/other.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(dict(url=url, path=str(p.relative_to(ROOT)), sha256=hashlib.sha256(blob).hexdigest(), bytes=len(blob),
                                fetched_utc=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), status="ok")) + "\n")
    time.sleep(0.4)
    return r.json()


def series(pairs):
    s = pd.Series({pd.Timestamp(int(t), unit="s", tz="UTC").normalize(): float(v) for t, v in pairs if v is not None})
    return s[~s.index.duplicated(keep="last")].sort_index()


if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    bases = {f.name.split("_")[1][:-4] for d in ("processed", "holdout") for f in (ROOT / "data" / d).glob("spot_*USDT_1h.parquet")} - STABLE
    P = get("https://api.llama.fi/protocols", "protocols")
    groups = {}
    for p in P:
        sym = (p.get("symbol") or "").upper()
        if sym in bases and p.get("gecko_id") and p.get("category") != "CEX":
            g = groups.setdefault(sym, {}).setdefault(p["gecko_id"], [])
            g.append(p)
    chosen = {s: max(gs.values(), key=lambda ps: sum(x.get("tvl") or 0 for x in ps)) for s, gs in groups.items()}
    rows, mapping = [], {}
    for s, ps in sorted(chosen.items()):
        tv, fe = [], []
        for p in ps:
            j = get(f"https://api.llama.fi/protocol/{p['slug']}", f"protocol_{p['slug']}")
            if j and j.get("tvl"):
                tv.append(series([(x["date"], x["totalLiquidityUSD"]) for x in j["tvl"]]))
            k = get(f"https://api.llama.fi/summary/fees/{p['slug']}?dataType=dailyFees", f"fees_{p['slug']}")
            if k and k.get("totalDataChart"):
                fe.append(series(k["totalDataChart"]))
        mapping[s] = dict(kind="protocol", gecko_id=ps[0]["gecko_id"], slugs=[p["slug"] for p in ps], n_tvl=len(tv), n_fees=len(fe))
        if tv:
            rows.append(pd.DataFrame({"tvl": pd.concat(tv, axis=1).sum(axis=1, min_count=1)}).assign(symbol=s))
        if fe:
            rows.append(pd.DataFrame({"fees": pd.concat(fe, axis=1).sum(axis=1, min_count=1)}).assign(symbol=s))
    C = get("https://api.llama.fi/v2/chains", "chains")
    for c in C:
        s = (c.get("tokenSymbol") or "").upper()
        if s in bases and s not in chosen and c.get("gecko_id"):
            j = get(f"https://api.llama.fi/v2/historicalChainTvl/{c['name']}", f"chain_{c['name']}")
            if j:
                rows.append(pd.DataFrame({"tvl": series([(x["date"], x["tvl"]) for x in j])}).assign(symbol=s))
                mapping[s] = dict(kind="chain", name=c["name"], gecko_id=c["gecko_id"])
    D = pd.concat(rows).reset_index().rename(columns={"index": "date"})
    D = D.groupby(["date", "symbol"]).agg(tvl=("tvl", "sum"), fees=("fees", "sum")).reset_index() if False else \
        D.groupby(["date", "symbol"]).first().reset_index()
    (ROOT / "data/manifests/defillama_symbol_map_2026-12-02.json").write_text(json.dumps(mapping, indent=1), encoding="utf-8")
    D[D.date <= "2024-12-31"].to_parquet(ROOT / "data/processed/defillama_fundamentals_daily.parquet")
    D[(D.date >= "2025-01-01") & (D.date <= "2026-10-31")].to_parquet(ROOT / "data/holdout/defillama_fundamentals_daily.parquet")
    D[D.date >= "2026-11-01"].to_parquet(ROOT / "data/prospective/defillama_fundamentals_daily.parquet")
    p = D[D.date <= "2024-12-31"]
    print("symbols", len(mapping), "protocol", sum(v["kind"] == "protocol" for v in mapping.values()),
          "chain", sum(v["kind"] == "chain" for v in mapping.values()), "| processed rows", len(p),
          "with fees", int(p.fees.notna().sum()), "| holdout/prospective written, not inspected")
