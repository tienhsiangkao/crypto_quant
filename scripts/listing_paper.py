"""P007 paper test: short new Binance spot listings via the perp vs the equal-weight top-200 basket
(research/registry/PROSPECTIVE.md P007). No orders are placed; a ledger of what the rule would hold.

Rules (operationalised):
  detection  daily list of spot symbols from the public market-data mirror (data-api.binance.vision
             /api/v3/ticker/price); a USDT symbol not seen before is a candidate; d0 = its first 1d kline
             (/api/v3/klines, startTime 0). Events: d0 >= 2026-12-01; stablecoins and leveraged tokens excluded.
  entry      00:00 UTC on d0+2 if a USDT-M perp (same ticker or 1000-prefixed) has a published 1h kline file for
             the day before entry; otherwise skipped (not shortable).
  exit       00:00 UTC on d0+62. Net = basket simple return - coin simple return - 2 x 15 bp + funding received
             (monthly funding files; 'pending' until published). Spot prices (archive 1d klines) proxy the perp.
  score      after >= 100 closed events: mean net > 0, median > 0, hit rate >= 55%.
Output: research/registry/listing_paper_ledger.csv, research/registry/listing_paper_status.md,
data/manifests/listing_paper.jsonl, data/manifests/spot_symbols_seen.json.
Usage: python scripts/listing_paper.py [YYYY-MM-DD]   (normally called from scripts/paper_signals.py)
"""
import datetime as dt
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import src  # noqa: F401,E402
import unlock_paper as UP  # noqa: E402
from src.data.binance_archive import fetch, latest_complete_day  # noqa: E402
from src.data.xs_panel import STABLE  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
API = "https://data-api.binance.vision/api/v3"
SEEN = ROOT / "data/manifests/spot_symbols_seen.json"
LEDGER = ROOT / "research/registry/listing_paper_ledger.csv"
START = dt.date(2026, 12, 1)
COST, ENTRY_D, EXIT_D = 0.0015, 2, 62
LCOLS = ["id", "ticker", "d0", "entry", "exit", "perp", "status", "reason", "coin_ret", "mkt_ret", "net_ex_funding",
         "funding", "net", "updated"]
EXCL = re.compile(r"(UP|DOWN|BULL|BEAR)USDT$")
_ses = requests.Session()
_ses.headers["User-Agent"] = "research-client/0.1"


def _get(path, **params):
    r = _ses.get(f"{API}/{path}", params=params, timeout=60)
    r.raise_for_status()
    return r.json()


def usdt_symbols():
    return sorted({x["symbol"] for x in _get("ticker/price") if x["symbol"].endswith("USDT")
                   and x["symbol"] not in STABLE and not EXCL.search(x["symbol"])})


def first_day(sym):
    k = _get("klines", symbol=sym, interval="1d", startTime=0, limit=1)
    return pd.Timestamp(int(k[0][0]), unit="ms", tz="UTC").floor("1D") if k else None


def detect(L, now):
    seen = json.loads(SEEN.read_text()) if SEEN.exists() else {}
    syms = usdt_symbols()
    fresh = [s for s in syms if s not in seen]
    seeding = not seen
    new = []
    for s in fresh:
        seen[s] = str(now)
        if seeding and s in UP.UNIV:          # first run: known universe is not new
            continue
        d0 = first_day(s)
        if d0 is None or d0.date() < START or (L.ticker == s).any():
            continue
        new.append(dict(id=f"{s}_{d0:%Y%m%d}", ticker=s, d0=d0, entry=d0 + pd.Timedelta(days=ENTRY_D),
                        exit=d0 + pd.Timedelta(days=EXIT_D), perp="", status="scheduled", reason="", updated=str(now)))
    SEEN.write_text(json.dumps(seen, indent=0, sort_keys=True))
    return new, len(syms), len(fresh)


def perp_at(sym, entry):
    day = (entry - pd.Timedelta(days=1)).date().isoformat()
    for p in (sym, "1000" + sym):
        if fetch("um", "klines", p, "1h", day, "daily") != "missing":
            return p
    return ""


def run(asof: dt.date, today: dt.date | None = None):
    today = today or dt.datetime.now(dt.timezone.utc).date()
    now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    L = pd.read_csv(LEDGER) if LEDGER.exists() else pd.DataFrame(columns=LCOLS)
    for c in ("d0", "entry", "exit"):
        L[c] = pd.to_datetime(L[c], utc=True)
    for c in ("perp", "reason", "status"):
        L[c] = L[c].fillna("").astype(str)
    new, n_syms, n_fresh = detect(L, now)
    if new:
        L = pd.concat([L, pd.DataFrame(new)], ignore_index=True)
    D = pd.Timestamp(asof, tz="UTC")
    need = L[L.status.isin(["scheduled", "open"]) & (L.entry <= D)].ticker.unique().tolist()
    P, QV = UP.panel(sorted(set(UP.UNIV) | set(need)), asof, force=set(need))
    if "BTCUSDT" not in P.columns or pd.isna(P.at[D, "BTCUSDT"]):
        raise RuntimeError(f"spot 1d files for {asof - dt.timedelta(days=1)} not published yet; ledger unchanged")
    R, _, _, nU = UP.market(P, QV)
    ms = np.expm1(R).where(UP.market.U).mean(axis=1)
    for i in L.index[(L.status == "scheduled") & (L.entry <= D)]:
        r = L.loc[i]
        p = perp_at(r.ticker, r.entry)
        if not p:
            L.loc[i, ["status", "reason"]] = ["skipped", "no USDT-M perp before entry"]
        elif r.ticker not in P.columns or r.entry not in P.index or pd.isna(P.at[r.entry, r.ticker]):
            L.loc[i, ["status", "reason"]] = ["skipped", "no spot price at entry"]
        else:
            L.loc[i, ["status", "perp"]] = ["open", p]
        L.loc[i, "updated"] = now
    for i in L.index[L.status.isin(["open", "closed"])]:
        r = L.loc[i]
        if r.status == "closed" and pd.notna(r.funding):
            continue
        if r.status == "open":
            end = min(r.exit, D)
            px = P[r.ticker].loc[:end].dropna()
            rc = float(px.iloc[-1] / P.at[r.entry, r.ticker] - 1)
            mw = ms.loc[(ms.index > r.entry) & (ms.index <= end)]
            if mw.isna().any():               # basket undefined on some day (price history too short): wait
                L.loc[i, "reason"] = "market basket undefined in window; not marked"
                continue
            rm = float(np.prod(1 + mw) - 1)
            L.loc[i, ["coin_ret", "mkt_ret"]] = [round(rc, 6), round(rm, 6)]
            if D >= r.exit:
                L.loc[i, "status"] = "closed"
                L.loc[i, "net_ex_funding"] = round(rm - rc - 2 * COST, 6)
                if px.index[-1] < r.exit:
                    L.loc[i, "reason"] = f"last spot price {px.index[-1]:%Y-%m-%d} (delisted?)"
            L.loc[i, "updated"] = now
        if L.loc[i, "status"] == "closed":
            fsum, why = UP.funding(r.perp, r.entry, r.exit, today)
            if np.isfinite(fsum):
                L.loc[i, "funding"] = round(fsum, 6)
                L.loc[i, "net"] = round(L.loc[i, "net_ex_funding"] + fsum, 6)
    L = L.sort_values(["d0", "ticker"]).reset_index(drop=True)
    out = L.copy()
    for c in ("d0", "entry", "exit"):
        out[c] = out[c].dt.strftime("%Y-%m-%d")
    out[LCOLS].to_csv(LEDGER, index=False)
    done = L[(L.status == "closed") & L.net.notna()]
    n = len(done)
    srt = done.net.sort_values(ascending=False)
    summ = dict(asof=str(asof), symbols_listed=n_syms, newly_seen=n_fresh, market_universe=nU,
                scheduled=int((L.status == "scheduled").sum()), open=int((L.status == "open").sum()),
                closed=int((L.status == "closed").sum()), scored=n, skipped=int((L.status == "skipped").sum()),
                mean_net=round(float(done.net.mean()), 5) if n else None, median_net=round(float(done.net.median()), 5) if n else None,
                hit=round(float((done.net > 0).mean()), 3) if n else None, worst=round(float(done.net.min()), 5) if n else None,
                funding_total=round(float(done.funding.sum()), 5) if n else None,
                top5_share=round(float(srt.head(5).sum() / srt.sum()), 3) if n and srt.sum() > 0 else None)
    with (ROOT / "data/manifests/listing_paper.jsonl").open("a") as fh:
        fh.write(json.dumps(summ) + "\n")
    pct = lambda v: "—" if v is None or pd.isna(v) else f"{v:+.1%}"  # noqa: E731
    lines = [f"# P007 new-listing short paper test — as of {asof} (UTC)", "",
             f"Spot USDT symbols listed today: {n_syms} ({n_fresh} not seen before). Market basket: {nU} coins.", "",
             f"Scored events: **{n} / 100** needed. Scheduled {summ['scheduled']}, open {summ['open']}, closed "
             f"{summ['closed']}, skipped {summ['skipped']}.", ""]
    if n:
        lines += [f"Mean net {pct(summ['mean_net'])}, median {pct(summ['median_net'])}, hit {summ['hit']:.0%}, worst "
                  f"{pct(summ['worst'])}, funding received in total {pct(summ['funding_total'])}.", ""]
    lines += ["Open paper shorts (coin vs basket since entry, before costs and funding):", ""]
    lines += [f"* {r.ticker} (perp {r.perp}) — listed {r.d0:%Y-%m-%d}, exit {r.exit:%Y-%m-%d}: coin {pct(r.coin_ret)}, "
              f"basket {pct(r.mkt_ret)}" for r in L[L.status == "open"].itertuples()] or ["* none"]
    lines += ["", "Waiting for entry:", ""]
    lines += [f"* {r.ticker} — listed {r.d0:%Y-%m-%d}, entry {r.entry:%Y-%m-%d}" for r in L[L.status == "scheduled"].itertuples()] or ["* none"]
    lines += ["", "Ledger: `research/registry/listing_paper_ledger.csv`. Rules: `scripts/listing_paper.py` docstring and PROSPECTIVE.md P007."]
    (ROOT / "research/registry/listing_paper_status.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    return summ


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    run(dt.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else
        latest_complete_day([("spot", "klines", "BTCUSDT", "1d")]))
