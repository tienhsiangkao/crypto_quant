"""Download daily en.wikipedia pageviews (user agent, all-access) for the coin articles resolved under H103's rule.

Input: data/raw/wikipedia/coin_articles.txt ("BASE:Article_title|BASE:Article_title|..."; resolved in the in-app browser).
Raw JSON -> data/raw/wikipedia/pv/; tidy parquet split by partition (processed <= 2024-12-31, holdout 2025-01-01..2026-10-31,
prospective >= 2026-11-01) as wiki_pageviews_daily.parquet. Provenance -> data/manifests/downloads/other.jsonl.
"""
import datetime as dt
import hashlib
import json
import re
import sys
import time
from pathlib import Path
from urllib.parse import quote

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/wikipedia/pv"
H = {"User-Agent": "research-client/0.1 (academic research; contact via repository)"}


def get(url, name):
    for i in range(6):
        try:
            r = requests.get(url, timeout=60, headers=H)
            if r.status_code == 404:
                return None
            r.raise_for_status()
            break
        except requests.RequestException as e:
            print("retry", name, type(e).__name__, file=sys.stderr)
            time.sleep(5 * (i + 1))
    else:
        raise RuntimeError(url)
    p = RAW / f"{re.sub(r'[^A-Za-z0-9_.-]', '_', name)}.json"
    p.write_bytes(r.content)
    with (ROOT / "data/manifests/downloads/other.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(dict(url=url, path=str(p.relative_to(ROOT)), sha256=hashlib.sha256(r.content).hexdigest(), bytes=len(r.content),
                                fetched_utc=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), status="ok")) + "\n")
    time.sleep(0.5)
    return r.json()


if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    pairs = [x.split(":", 1) for x in (ROOT / "data/raw/wikipedia/coin_articles.txt").read_text(encoding="utf-8").strip().split("|")]
    rows = []
    for base, title in pairs:
        url = ("https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/"
               f"{quote(title.replace(' ', '_'), safe='')}/daily/2015070100/2026113000")
        cached = RAW / f"{re.sub(r'[^A-Za-z0-9_.-]', '_', base)}.json"
        j = json.loads(cached.read_text(encoding="utf-8")) if cached.exists() else get(url, f"{base}")   # resume after interruption
        if not j:
            print("no data", base, title)
            continue
        for it in j["items"]:
            rows.append((base, pd.Timestamp(it["timestamp"][:8], tz="UTC"), int(it["views"])))
        print(base, title, len(j["items"]))
    D = pd.DataFrame(rows, columns=["base", "date", "views"])
    for d, lo, hi in [("processed", None, "2025-01-01"), ("holdout", "2025-01-01", "2026-11-01"), ("prospective", "2026-11-01", None)]:
        x = D
        if lo:
            x = x[x.date >= pd.Timestamp(lo, tz="UTC")]
        if hi:
            x = x[x.date < pd.Timestamp(hi, tz="UTC")]
        x.reset_index(drop=True).to_parquet(ROOT / "data" / d / "wiki_pageviews_daily.parquet")
        print(d, len(x), x.base.nunique())
