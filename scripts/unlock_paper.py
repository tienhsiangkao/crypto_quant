"""P006 paper test: unlock-window short vs the equal-weight top-200 basket (research/registry/PROSPECTIVE.md P006).
No orders are placed; this only keeps a ledger of what the registered rule would have held.

Rules (H024 events, P006 trade), operationalised:
  snapshot  DeFiLlama emission schedules re-fetched on the first run of each calendar month into
            data/raw/defillama/snapshots/YYYY-MM-DD/ (the 2026-11-30 research snapshot is never modified).
  events    from the latest snapshot: cliff unlocks (aggregated per coin-day) with seller_pct >= 2% (SELLER) or
            other_pct >= 2% and seller_pct < 0.5% (OTHER); first event per coin and kind within 30 days (E038).
            An event is scheduled only if its entry day d0-5 is after the snapshot date (known in advance);
            scheduled events that vanish from a later snapshot before entry are cancelled.
  entry     00:00 UTC price on d0-5 (xs_panel convention: "price at day d" = 00:00 UTC price); requires the coin
            to have traded on Binance spot for >= 55 contiguous days at entry (>= 60 at d0, as in E038).
  exit      00:00 UTC price on d0+5 (10 daily returns; the tested H024 CAR[-5,+5] also included the day before
            entry, which the registered P006 trade omits). P&L = -(sum of daily log returns minus the equal-weight top-200 market
            return, xs_panel universe rules) - 2 x 15 bp, plus perp funding received while short when a
            same-coin perp existed at entry (monthly funding files; 'pending' until published).
  score     after >= 100 closed events: success if mean net > 0, median > 0 and hit rate >= 55%.
Data: Binance spot 1d klines (monthly files, daily files for months not yet published), the 588-symbol
universe of data/manifests/spot_usdt_universe_2026-11-29.json plus event coins.
Output: research/registry/unlock_paper_ledger.csv, research/registry/unlock_paper_status.md, data/manifests/unlock_paper.jsonl.
Usage: python scripts/unlock_paper.py [YYYY-MM-DD]   (normally called from scripts/paper_signals.py)
"""
import datetime as dt
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import src  # noqa: F401,E402
from src.data.binance_archive import fetch, latest_complete_day, remote_path  # noqa: E402
from src.data.store import KCOLS, _read_zip_csv, _to_utc  # noqa: E402
from src.data.unlocks import build_events, fetch_snapshot  # noqa: E402
from src.data.xs_panel import STABLE  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DL = ROOT / "data/raw/defillama"
SNAPROOT = DL / "snapshots"
LEDGER = ROOT / "research/registry/unlock_paper_ledger.csv"
NEG = ROOT / "data/manifests/archive_missing_cache.json"
UNIV = sorted(set(json.loads((ROOT / "data/manifests/spot_usdt_universe_2026-11-29.json")
                             .read_text(encoding="utf-8"))["keep"]) - STABLE)
PERP_MAP = json.loads((ROOT / "data/manifests/spot_perp_map_2026-11-29.json").read_text())["spot_to_perp"]
COST, PRE, POST, MIN_AGE, TOP_N, HISTORY = 0.0015, 5, 5, 55, 200, 150
LCOLS = ["id", "kind", "ticker", "d0", "entry", "exit", "size", "snapshot", "status", "reason", "perp",
         "car", "net_ex_funding", "funding", "net", "updated"]


# ---------------------------------------------------------------- snapshots and events
def snapshots():
    out = [(dt.date(2026, 11, 30), DL)]  # research snapshot (E038)
    if SNAPROOT.exists():
        out += [(dt.date.fromisoformat(p.name), p) for p in sorted(SNAPROOT.iterdir()) if (p / "manifest.json").exists()]
    return sorted(out)


def ensure_snapshot(today: dt.date):
    d, _ = snapshots()[-1]
    if (d.year, d.month) < (today.year, today.month):
        man = fetch_snapshot(SNAPROOT / today.isoformat())
        print(f"DeFiLlama snapshot {today}: {man['status']}")
    return snapshots()[-1]


def events(snap_date, path):
    f = ROOT / f"data/processed/unlock_events_snap_{snap_date}.parquet"
    if not f.exists():
        build_events(path).to_parquet(f)
    return pd.read_parquet(f)


def candidates(E):
    s = E[E.seller_pct >= 0.02].assign(kind="SELLER", size=lambda x: x.seller_pct)
    o = E[(E.other_pct >= 0.02) & (E.seller_pct.fillna(0) < 0.005)].assign(kind="OTHER", size=lambda x: x.other_pct)
    return pd.concat([s, o])[["kind", "ticker", "day", "size"]].sort_values("day")


# ---------------------------------------------------------------- prices (spot 1d klines)
def _months(a: dt.date, b: dt.date):
    out, y, m = [], a.year, a.month
    while (y, m) <= (b.year, b.month):
        out.append(f"{y:04d}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def panel(symbols, asof: dt.date, force=()):
    """P[d] = 00:00 UTC price (close of the 1d kline of d-1); QV[d] = quote volume of day d-1."""
    start = asof - dt.timedelta(days=HISTORY)
    cur = asof.strftime("%Y-%m")
    months = _months(start, asof)
    neg = set(json.loads(NEG.read_text())) if NEG.exists() else set()
    old = {m for m in months if m < (asof.replace(day=1) - dt.timedelta(days=1)).strftime("%Y-%m")}

    def monthly(s, m):
        url, p = remote_path("spot", "klines", s, "1d", m, "monthly")
        if p.exists():
            return p
        if url in neg:
            return None
        st = fetch("spot", "klines", s, "1d", m, "monthly")
        if st == "missing" and m in old:
            neg.add(url)
        return p if p.exists() else None

    def one(s):
        files, prev = [], False
        for m in months:
            p = monthly(s, m) if m < cur else None
            if p is not None:
                files.append(p)
                prev = True
                continue
            if not (prev or s in force):
                continue
            y, mm = map(int, m.split("-"))
            d, got = dt.date(y, mm, 1), False
            while d.strftime("%Y-%m") == m and d < asof:
                if fetch("spot", "klines", s, "1d", d.isoformat(), "daily") in ("ok", "cached", "ok_nochecksum"):
                    files.append(remote_path("spot", "klines", s, "1d", d.isoformat(), "daily")[1])
                    got = True
                d += dt.timedelta(days=1)
            prev = got
        if not files:
            return s, None
        k = pd.concat([_read_zip_csv(f, KCOLS) for f in files])
        k.index = _to_utc(k["open_time"]) + pd.Timedelta(days=1)
        k = k[~k.index.duplicated(keep="last")].sort_index()
        return s, k[["close", "quote_volume"]].astype(float)

    with ThreadPoolExecutor(16) as ex:
        res = dict(ex.map(one, symbols))
    NEG.write_text(json.dumps(sorted(neg)))
    res = {s: k for s, k in res.items() if k is not None and len(k)}
    idx = pd.date_range(pd.Timestamp(start, tz="UTC"), pd.Timestamp(asof, tz="UTC"), freq="1D")
    P = pd.DataFrame({s: k.close for s, k in res.items()}).reindex(idx)
    QV = pd.DataFrame({s: k.quote_volume for s, k in res.items()}).reindex(idx)
    return P, QV


def market(P, QV):
    present = P.notna()
    age = pd.DataFrame(0, index=P.index, columns=P.columns)
    for s in P.columns:                       # contiguous-run age, gap > 7 days resets (xs_panel)
        a, run_age, gap = present[s].values, 0, 99
        out = np.zeros(len(a), int)
        for i, ok in enumerate(a):
            if ok:
                run_age = run_age + 1 if gap <= 7 else 1
                gap = 0
            else:
                gap += 1
            out[i] = run_age if ok else 0
        age[s] = out
    R = np.log(P).diff()
    R[age <= 1] = np.nan
    qv30 = QV.rolling(30, min_periods=20).mean()
    elig = (age >= 60) & P.notna() & qv30.notna()
    U = elig & (qv30.where(elig).rank(axis=1, ascending=False) <= TOP_N)
    mkt = R.where(U).mean(axis=1)
    market.U = U  # exposed for scripts/listing_paper.py (simple-return basket)
    return R, mkt, age, int(U.iloc[-1].sum())


# ---------------------------------------------------------------- funding received by a short perp
def funding(perp, entry, exit_, today):
    parts = []
    for m in _months(entry.date(), (exit_ - pd.Timedelta(seconds=1)).date()):
        fetch("um", "fundingRate", perp, None, m, "monthly")
        p = remote_path("um", "fundingRate", perp, None, m, "monthly")[1]
        if not p.exists():
            y, mm = map(int, m.split("-"))
            due = dt.date(y + (mm == 12), mm % 12 + 1, 1) + dt.timedelta(days=7)  # monthly file publication lag
            if today < due:
                return np.nan, "pending"
            continue                          # no file long after month end: perp not trading that month
        parts.append(_read_zip_csv(p, ["calc_time", "funding_interval_hours", "last_funding_rate"]))
    if not parts:
        return 0.0, "no perp listed"
    f = pd.concat(parts)
    t = _to_utc(f.iloc[:, 0])
    if t.min() > entry:                       # perp not yet listed at entry: spot short, no funding
        return 0.0, "no_perp_at_entry"
    r = f.iloc[:, -1].astype(float).values
    return float(r[(t > entry) & (t <= exit_)].sum()), "perp"


# ---------------------------------------------------------------- main
def run(asof: dt.date, today: dt.date | None = None):
    today = today or dt.datetime.now(dt.timezone.utc).date()
    sd, spath = ensure_snapshot(today)
    L = pd.read_csv(LEDGER, parse_dates=["d0", "entry", "exit"]) if LEDGER.exists() else pd.DataFrame(columns=LCOLS)
    for c in ("d0", "entry", "exit"):
        L[c] = pd.to_datetime(L[c], utc=True)
    for c in ("perp", "reason", "snapshot", "status"):
        L[c] = L[c].fillna("").astype(str)
    now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    # 1) schedule new events from the latest snapshot (entry strictly after the snapshot day)
    C = candidates(events(sd, spath))
    C = C[C.day - pd.Timedelta(days=PRE) > pd.Timestamp(sd, tz="UTC")]
    keys = set(zip(C.kind, C.ticker, C.day))
    new = []
    for r in C.itertuples():
        live = L[(L.kind == r.kind) & (L.ticker == r.ticker) & ~L.status.isin(["cancelled", "skipped"])]
        if ((live.d0 > r.day - pd.Timedelta(days=30)) & (live.d0 <= r.day)).any() or \
                any(n["kind"] == r.kind and n["ticker"] == r.ticker and r.day - n["d0"] < pd.Timedelta(days=30) for n in new):
            continue
        new.append(dict(id=f"{r.ticker}_{r.day:%Y%m%d}_{r.kind}", kind=r.kind, ticker=r.ticker, d0=r.day,
                        entry=r.day - pd.Timedelta(days=PRE), exit=r.day + pd.Timedelta(days=POST),
                        size=round(float(r.size), 5), snapshot=str(sd), status="scheduled", reason="",
                        perp=PERP_MAP.get(r.ticker, ""), updated=now))
    if new:
        L = pd.concat([L, pd.DataFrame(new)], ignore_index=True)
    # 2) cancel scheduled events that a newer snapshot no longer lists
    gone = (L.status == "scheduled") & (L.snapshot != str(sd)) & (L.entry > pd.Timestamp(sd, tz="UTC")) & \
        ~pd.Series([(k, t, d) in keys for k, t, d in zip(L.kind, L.ticker, L.d0)], index=L.index)
    L.loc[gone, ["status", "reason", "updated"]] = ["cancelled", f"absent from snapshot {sd}", now]
    # 3) prices and market
    need = L[L.status.isin(["scheduled", "open"]) & (L.entry <= pd.Timestamp(asof, tz="UTC"))].ticker.unique().tolist()
    P, QV = panel(sorted(set(UNIV) | set(need)), asof, force=set(need))
    D = pd.Timestamp(asof, tz="UTC")
    if "BTCUSDT" not in P.columns or pd.isna(P.at[D, "BTCUSDT"]):
        raise RuntimeError(f"spot 1d files for {asof - dt.timedelta(days=1)} not published yet; ledger unchanged")
    R, mkt, age, nU = market(P, QV)
    AB = R.sub(mkt, axis=0)
    for i in L.index[L.status == "scheduled"]:
        r = L.loc[i]
        if r.entry > D:
            continue
        t = r.ticker
        if t not in P.columns or r.entry not in P.index or pd.isna(P.at[r.entry, t]):
            L.loc[i, ["status", "reason"]] = ["skipped", "no Binance spot price at entry"]
        elif age.at[r.entry, t] < MIN_AGE:
            L.loc[i, ["status", "reason"]] = ["skipped", f"listed < {MIN_AGE + PRE} days at d0"]
        else:
            L.loc[i, "status"] = "open"
        L.loc[i, "updated"] = now
    for i in L.index[L.status.isin(["open", "closed"])]:
        r = L.loc[i]
        if r.status == "closed" and pd.notna(r.funding):
            continue
        if r.status == "open":
            end = min(r.exit, D)
            seg = AB.loc[(AB.index > r.entry) & (AB.index <= end), r.ticker]
            L.loc[i, "car"] = round(float(seg.sum()), 6)
            if D >= r.exit:
                L.loc[i, "status"] = "closed"
                L.loc[i, "net_ex_funding"] = round(-float(seg.sum()) - 2 * COST, 6)
                cov = seg.notna().mean() if len(seg) else 0.0
                L.loc[i, "reason"] = "" if cov >= 0.999 else f"price coverage {cov:.0%} (exit at last price)"
            L.loc[i, "updated"] = now
        if L.loc[i, "status"] == "closed":
            if r.perp:
                fsum, why = funding(r.perp, r.entry, r.exit, today)
            else:
                fsum, why = 0.0, "no perp"
            if np.isfinite(fsum):
                L.loc[i, "funding"] = round(fsum, 6)
                L.loc[i, "net"] = round(L.loc[i, "net_ex_funding"] + fsum, 6)
                if why != "perp":
                    L.loc[i, "reason"] = (str(L.loc[i, "reason"]) + f" {why}").strip()
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    L = L.sort_values(["d0", "ticker"]).reset_index(drop=True)
    out = L.copy()
    for c in ("d0", "entry", "exit"):
        out[c] = out[c].dt.strftime("%Y-%m-%d")
    out[LCOLS].to_csv(LEDGER, index=False)
    # 4) status
    cl = L[L.status == "closed"]
    done = cl[cl.net.notna()]
    n = len(done)
    srt = done.net.sort_values(ascending=False)
    summ = dict(asof=str(asof), snapshot=str(sd), market_universe=nU,
                scheduled=int((L.status == "scheduled").sum()), open=int((L.status == "open").sum()),
                closed=len(cl), scored=n, skipped=int((L.status == "skipped").sum()),
                cancelled=int((L.status == "cancelled").sum()),
                mean_net=round(float(done.net.mean()), 5) if n else None,
                median_net=round(float(done.net.median()), 5) if n else None,
                hit=round(float((done.net > 0).mean()), 3) if n else None,
                worst=round(float(done.net.min()), 5) if n else None,
                top5_share=round(float(srt.head(5).sum() / srt.sum()), 3) if n and srt.sum() > 0 else None)
    with (ROOT / "data/manifests/unlock_paper.jsonl").open("a") as fh:
        fh.write(json.dumps(summ) + "\n")
    op = L[L.status == "open"]
    up = L[(L.status == "scheduled") & (L.entry <= D + pd.Timedelta(days=30))]
    onb = set(P.columns[P.loc[D].notna()])
    up_on, n_off = up[up.ticker.isin(onb)], int((~up.ticker.isin(onb)).sum())
    pct = lambda v: "—" if v is None or pd.isna(v) else f"{v:+.1%}"  # noqa: E731
    lines = [f"# P006 unlock-window paper test — as of {asof} (UTC)", "",
             f"Schedule snapshot: DeFiLlama {sd}. Market basket: {nU} coins (equal-weight top-200).", "",
             f"Scored events: **{n} / 100** needed. Scheduled {summ['scheduled']}, open {summ['open']}, closed "
             f"{summ['closed']}, skipped {summ['skipped']}, cancelled {summ['cancelled']}.", ""]
    if n:
        lines += [f"Mean net {pct(summ['mean_net'])}, median {pct(summ['median_net'])}, hit {summ['hit']:.0%}, worst "
                  f"{pct(summ['worst'])}, top-5 share {summ['top5_share'] if summ['top5_share'] is not None else '—'}.", ""]
    lines += ["Open paper shorts (vs market, P&L to date excludes costs):", ""]
    lines += [f"* {r.ticker} — unlock {r.d0:%Y-%m-%d} ({r.kind}, {r.size:.1%} of unlocked), exit {r.exit:%Y-%m-%d}, "
              f"excess return so far {pct(r.car)}" for r in op.itertuples()] or ["* none"]
    lines += ["", "Entries due in the next 30 days (coins trading on Binance spot today):", ""]
    lines += [f"* {r.ticker} — enter {r.entry:%Y-%m-%d}, unlock {r.d0:%Y-%m-%d} ({r.kind}, {r.size:.1%})"
              for r in up_on.itertuples()] or ["* none"]
    lines += ["", f"Plus {n_off} scheduled events in that window for coins not in the Binance spot universe "
              "(they are skipped at entry unless listed by then)."]
    lines += ["", "Ledger: `research/registry/unlock_paper_ledger.csv`. Rules: `scripts/unlock_paper.py` docstring and PROSPECTIVE.md P006."]
    (ROOT / "research/registry/unlock_paper_status.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    return summ


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    run(dt.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else
        latest_complete_day([("spot", "klines", "BTCUSDT", "1d")]))
