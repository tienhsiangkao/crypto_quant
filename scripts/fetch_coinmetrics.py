"""Download Coin Metrics Community API daily metrics (public, no key) for H097 (exchange flows) and H098 (MVRV).

Raw JSON pages -> data/raw/coinmetrics/; tidy parquet split by partition (processed <= 2024-12-31, holdout 2025-01-01..
2026-10-31, prospective >= 2026-11-01): coinmetrics_flows_daily.parquet (btc, eth) and coinmetrics_mvrv_daily.parquet.
Provenance appended to data/manifests/downloads/other.jsonl. Values are the current vintage (not point-in-time).
"""
import datetime as dt
import hashlib
import json
import sys
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/coinmetrics"
API = "https://community-api.coinmetrics.io/v4"
H = {"User-Agent": "research-client/0.1"}
EXCL = {"usdt", "usdc", "busd", "dai", "gusd", "pax", "husd", "usdk", "sai", "paxg", "xaut", "wbtc", "weth", "hbtc", "renbtc", "wnxm"}


def get(url, name):
    for i in range(6):
        try:
            r = requests.get(url, timeout=120, headers=H)
            r.raise_for_status()
            break
        except requests.RequestException as e:
            print("retry", url, e, file=sys.stderr)
            time.sleep(5 * (i + 1))
    else:
        raise RuntimeError(url)
    blob = r.content
    p = RAW / f"{name}.json"
    p.write_bytes(blob)
    with (ROOT / "data/manifests/downloads/other.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(dict(url=url, path=str(p.relative_to(ROOT)), sha256=hashlib.sha256(blob).hexdigest(), bytes=len(blob),
                                fetched_utc=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), status="ok")) + "\n")
    time.sleep(1.0)
    return r.json()


def series(assets, metrics, tag):
    rows, url, k = [], (f"{API}/timeseries/asset-metrics?assets={','.join(assets)}&metrics={','.join(metrics)}"
                        f"&frequency=1d&start_time=2010-01-01&page_size=10000&ignore_unsupported_errors=true"), 0
    while url:
        j = get(url, f"{tag}_{k:03d}")
        rows += j["data"]
        url, k = j.get("next_page_url"), k + 1
    D = pd.DataFrame(rows)
    D["date"] = pd.to_datetime(D.time, utc=True).dt.normalize()
    for m in metrics:
        D[m] = pd.to_numeric(D.get(m), errors="coerce")
    return D[["asset", "date", *metrics]].sort_values(["asset", "date"])


def split(D, name):
    cuts = [("processed", None, "2025-01-01"), ("holdout", "2025-01-01", "2026-11-01"), ("prospective", "2026-11-01", None)]
    for d, lo, hi in cuts:
        x = D
        if lo:
            x = x[x.date >= pd.Timestamp(lo, tz="UTC")]
        if hi:
            x = x[x.date < pd.Timestamp(hi, tz="UTC")]
        (ROOT / "data" / d).mkdir(parents=True, exist_ok=True)
        x.reset_index(drop=True).to_parquet(ROOT / "data" / d / name)
        print(d, name, len(x), x.asset.nunique())


if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    cat = get(f"{API}/catalog-v2/asset-metrics?metrics=CapMVRVCur&page_size=10000", "catalog_mvrv")
    assets = sorted(a["asset"] for a in cat["data"] if "_" not in a["asset"] and a["asset"] not in EXCL)
    print(len(assets), assets)
    split(series(["btc", "eth"], ["FlowInExUSD", "FlowOutExUSD", "CapMrktCurUSD"], "flows"), "coinmetrics_flows_daily.parquet")
    M = pd.concat([series(assets[i:i + 20], ["CapMVRVCur", "CapMrktCurUSD"], f"mvrv{i:03d}") for i in range(0, len(assets), 20)])
    split(M, "coinmetrics_mvrv_daily.parquet")
