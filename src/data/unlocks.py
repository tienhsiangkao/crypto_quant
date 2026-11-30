"""Token-unlock events from DeFiLlama emission datasets, mapped to Binance spot tickers.

Raw: data/raw/defillama/emissions/<protocol>.json, data/raw/defillama/protocols.json (fetched 2026-11-30).
Event = (protocol, UTC day) aggregate of CLIFF unlocks. Size = cliff tokens / documented cumulative unlocked
supply on the previous day (sum over all documented allocation series). Recipient type:
  seller  = categories insiders, privateSale (team, advisors, investors)
  other   = airdrop, noncirculating, Uncategorized, publicSale, ... (community / treasury / unknown)
Ticker mapping: protocol defillamaIds -> protocols.json symbol; tickers claimed by more than one emission
dataset are dropped as ambiguous. Caveat: schedules are documented as of the fetch date (look-ahead risk).
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data/raw/defillama"
SELLER = {"insiders", "privateSale"}


def _ts(x):
    return pd.Timestamp(int(float(x)), unit="s", tz="UTC").floor("1D")


def _symbol_map(raw=RAW):
    P = json.loads((Path(raw) / "protocols.json").read_text(encoding="utf-8"))
    return {str(p.get("id")): (p.get("symbol") or "").upper() for p in P}


def build_events(raw=RAW) -> pd.DataFrame:
    """raw: a snapshot directory holding protocols.json and emissions/*.json (default: research snapshot)."""
    raw = Path(raw)
    sym = _symbol_map(raw)
    claims = defaultdict(set)
    datasets = {}
    for f in sorted((raw / "emissions").glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        syms = {sym.get(str(i).split("#")[-1]) or sym.get(str(i)) for i in d.get("defillamaIds") or []}
        syms = {s for s in syms if s and s not in ("-", "")}
        if len(syms) != 1:
            continue
        s = syms.pop()
        claims[s].add(f.stem)
        datasets[f.stem] = (s, d)
    rows = []
    for stem, (s, d) in datasets.items():
        if len(claims[s]) > 1:          # ambiguous ticker
            continue
        series = (d.get("documentedData") or {}).get("data") or []
        if not series:
            continue
        cols = []
        for ser in series:
            x = pd.Series({_ts(p["timestamp"]): float(p.get("unlocked") or 0) for p in ser["data"]})
            cols.append(x[~x.index.duplicated(keep="last")])
        cum = pd.concat(cols, axis=1).sort_index().ffill().fillna(0.0).sum(axis=1)  # documented unlocked supply
        ev = defaultdict(lambda: {"seller": 0.0, "other": 0.0})
        for e in (d.get("metadata") or {}).get("events") or []:
            if e.get("unlockType") != "cliff":
                continue
            n = float(sum(x for x in (e.get("noOfTokens") or []) if isinstance(x, (int, float))))
            if n <= 0:
                continue
            day = _ts(e["timestamp"])
            ev[day]["seller" if e.get("category") in SELLER else "other"] += n
        for day, v in ev.items():
            prev = cum[cum.index < day]
            base = float(prev.iloc[-1]) if len(prev) else np.nan
            rows.append(dict(protocol=stem, symbol=s, ticker=f"{s}USDT", day=day, seller_tokens=v["seller"],
                             other_tokens=v["other"], unlocked_before=base,
                             seller_pct=v["seller"] / base if base and base > 0 else np.nan,
                             other_pct=v["other"] / base if base and base > 0 else np.nan))
    return pd.DataFrame(rows).sort_values(["day", "ticker"]).reset_index(drop=True)


LIST_URL = "https://defillama-datasets.llama.fi/emissionsProtocolsList"
EMI_URL = "https://defillama-datasets.llama.fi/emissions/{}"
PROTO_URL = "https://api.llama.fi/protocols"


def fetch_snapshot(dest: Path, workers: int = 8) -> dict:
    """Download the emission-schedule list, every listed dataset and the protocol list into `dest`."""
    import datetime as dt
    from concurrent.futures import ThreadPoolExecutor

    import requests
    ses = requests.Session()
    ses.headers["User-Agent"] = "research-client/0.1"

    def get(url):
        for k in range(4):
            try:
                r = ses.get(url, timeout=60)
                if r.status_code == 404:
                    return None
                r.raise_for_status()
                return r.content
            except requests.RequestException:
                import time
                time.sleep(2 * (k + 1))
        return None

    dest = Path(dest)
    (dest / "emissions").mkdir(parents=True, exist_ok=True)
    lst, proto = get(LIST_URL), get(PROTO_URL)
    if lst is None or proto is None:
        raise RuntimeError("DeFiLlama list/protocols fetch failed")
    (dest / "emissionsProtocolsList.json").write_bytes(lst)
    (dest / "protocols.json").write_bytes(proto)
    names = json.loads(lst)

    def one(n):
        b = get(EMI_URL.format(n))
        if b is None:
            return "missing"
        (dest / "emissions" / f"{n}.json").write_bytes(b)
        return "ok"

    with ThreadPoolExecutor(workers) as ex:
        st = list(ex.map(one, names))
    man = dict(source=f"{EMI_URL.format('<protocol>')} and {PROTO_URL}",
               fetched_utc=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), n_list=len(names),
               status={k: st.count(k) for k in set(st)})
    (dest / "manifest.json").write_text(json.dumps(man, indent=1), encoding="utf-8")
    return man
