"""Forward-testing harness: fetch newly published months (>= 2026-11) into data/prospective/ and update
the status of the prospective pre-registrations (research/registry/PROSPECTIVE.md).

  P001/P002  H003 / H002 statistics on prospective hours (95-day warm-up from earlier data); INTERIM until
             2027-11 (scoring window 2026-11..2027-10)
  P005       leverage regime LEV (E034 definition) on prospective days; trigger = >= 60 ON days
  P003/P004  need external data (T-bills; Bybit listing re-scrape) -> reported as "manual"
Output: research/registry/prospective_status.md (overwritten) and data/manifests/prospective_log.jsonl (append).
Usage: python scripts/forward_update.py
"""
import datetime as dt
import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import src  # noqa: F401,E402  (numerical safety options)
from src.data.binance_archive import fetch, months, remote_path  # noqa: E402
from src.data.store import HOLD, KCOLS, PROC, _to_utc  # noqa: E402
from src.data.xs_panel import ORIGINAL  # noqa: E402
from src.signals.hourly import hourly_returns, sigma, stat_h002, stat_h003, highvol_flag  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PRO = ROOT / "data" / "prospective"
START = "2026-11"
CORE = ("BTCUSDT", "ETHUSDT", "ETHBTC")


def last_complete_month(today=None):
    today = today or dt.date.today()
    first = today.replace(day=1)
    prev = first - dt.timedelta(days=1)
    return f"{prev.year:04d}-{prev.month:02d}"


def read_zip(path, names):
    with zipfile.ZipFile(path) as z:
        raw = z.read(z.namelist()[0])
    hdr = 0 if raw[:1].isalpha() else None
    df = pd.read_csv(io.BytesIO(raw), header=hdr)
    if hdr is None:
        df.columns = names[: df.shape[1]]
    return df


def update_data(ms):
    got = {}
    for s in CORE:
        for m in ms:
            st = fetch("spot", "klines", s, "1m", m)
            got.setdefault(f"spot_{s}", []).append((m, st))
    for s in sorted(ORIGINAL):
        for m in ms:
            fetch("um", "fundingRate", s, "-", m)
    PRO.mkdir(parents=True, exist_ok=True)
    for s in CORE:
        parts = []
        for m in ms:
            _, p = remote_path("spot", "klines", s, "1m", m)
            if p.exists():
                parts.append(read_zip(p, KCOLS))
        if parts:
            df = pd.concat(parts)
            df.columns = KCOLS[: df.shape[1]]
            df["open_time"] = _to_utc(df["open_time"])
            df = df.drop(columns=[c for c in ("close_time", "ignore") if c in df]).drop_duplicates("open_time").set_index("open_time").sort_index()
            df = df.apply(pd.to_numeric, errors="coerce")
            df = df.reindex(pd.date_range(df.index[0], df.index[-1], freq="1min"))  # explicit NaN for missing minutes (as store.build_klines)
            df.index.name = "open_time"
            df.to_parquet(PRO / f"spot_{s}_1m.parquet", compression="zstd")
    fr = {}
    for s in sorted(ORIGINAL):
        parts = []
        for m in ms:
            _, p = remote_path("um", "fundingRate", s, "-", m)
            if p.exists():
                parts.append(read_zip(p, ["calc_time", "funding_interval_hours", "funding_rate"]))
        if parts:
            f = pd.concat(parts)
            f.index = _to_utc(f.iloc[:, 0])
            fr[s] = f.iloc[:, -1].astype(float)
    if fr:
        pd.DataFrame(fr).to_parquet(PRO / "um_original_funding.parquet", compression="zstd")
    return got


def lev_series():
    f = PRO / "um_original_funding.parquet"
    if not f.exists():
        return None
    F = pd.read_parquet(f)
    out = {}
    for s in F.columns:
        x = F[s].dropna()
        x.index = x.index.floor("h")
        d = x.groupby(x.index.ceil("1D")).sum().asfreq("1D", fill_value=0.0)
        out[s] = d.rolling(7, min_periods=7).sum()
    return pd.DataFrame(out).median(axis=1) * 365 / 7


def interim_stats():
    rs = {}
    for a in CORE:
        p = PRO / f"spot_{a}_1m.parquet"
        if not p.exists():
            return None
        t0 = pd.Timestamp(f"{START}-01", tz="UTC")
        hist = pd.read_parquet(HOLD / f"spot_{a}_1m.parquet")
        hist = hist[(hist.index < t0) & (hist.index >= t0 - pd.Timedelta(days=95))]   # warm-up strictly before START
        new = pd.read_parquet(p)
        df = pd.concat([hist, new[new.index >= t0]])
        df = df[~df.index.duplicated(keep="last")].sort_index()
        rs[a] = hourly_returns(df)
    R = pd.DataFrame(rs).fillna(0.0)
    keep = np.asarray(R.index >= pd.Timestamp(f"{START}-01", tz="UTC"))
    if keep.sum() < 24 * 20:
        return None
    out = {}
    for a in CORE:
        sig = sigma(R[a].values)
        out[a] = dict(H003=stat_h003(R[a].values[keep], sig[keep], hv=highvol_flag(sig)[keep]),
                      H002=stat_h002(R[a].values[keep], sig[keep]))
    out["pooled"] = {k: float(np.mean([out[a][k] for a in CORE])) for k in ("H003", "H002")}
    out["n_hours"] = int(keep.sum())
    return out


def main():
    end = last_complete_month()
    ms = months(START, end) if end >= START else []
    got = update_data(ms) if ms else {}
    lev = lev_series()
    stats = interim_stats() if ms else None
    now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    lines = [f"# Prospective status (auto-generated {now})", "",
             f"Complete months available: {', '.join(ms) if ms else 'none yet (first prospective month 2026-11 not published)'}", ""]
    if lev is not None and len(lev.dropna()):
        on = int((lev.dropna() >= 0.15).sum())
        lines += [f"**P005 regime:** median LEV {lev.dropna().median():.1%}/yr, ON days {on} (trigger at 60).", ""]
    if stats:
        lines += [f"**P001 (H003) interim pooled D:** {stats['pooled']['H003']:+.4f} (prediction > 0; score after 2027-10)",
                  f"**P002 (H002) interim pooled b:** {stats['pooled']['H002']:+.4f} (prediction > 0; score after 2027-10)",
                  f"Hours used: {stats['n_hours']}", ""]
    lines += ["P003 (rf-aware carry) and P004 (first-shortability events) need external data — run manually.", ""]
    (ROOT / "research/registry/prospective_status.md").write_text("\n".join(lines), encoding="utf-8")
    rec = dict(utc=now, months=ms, lev_median=None if lev is None else float(lev.dropna().median()) if len(lev.dropna()) else None,
               on_days=None if lev is None else int((lev.dropna() >= 0.15).sum()), stats=stats)
    with (ROOT / "data/manifests/prospective_log.jsonl").open("a") as f:
        f.write(json.dumps(rec, default=float) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
