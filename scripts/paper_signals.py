"""Daily paper-trading signals for the regime-gated strategies (H021a, H021b). No orders are placed.

As of UTC day D (default: today; uses daily archive files, which Binance publishes for completed days):
  regime   LEV nowcast from premium-index klines of the original 87 perps (src/signals/regime.py; validated
           Jan-Mar 2024: daily LEV corr 0.997 with actual funding, 100% ON/OFF agreement); ON if >= 15%/yr
  H021a    E018 target book (X-sectional residual momentum, original universe top-50, beta-neutral perps),
           staggered 7 days, gated by the regime
  H021b    E009 tail target book (short high / long low f24 funding among perp-volume ranks 41-150),
           f24 from the premium-index funding nowcast, staggered 3 days, gated by the regime
Deviation from E018/E009 (live feasibility): tradability uses the perp's 01:00 price on D-1, because the
day-D 01:00 bar is not in any completed daily file when the signal is computed.
Data window: the last 130 days of daily files (spot 1h for the original universe, perp 1h + premium index).
Output: data/paper/YYYY-MM-DD.json, research/registry/paper_status.md, data/manifests/paper_signals.jsonl.
Default as-of day: the latest UTC day D whose D-1 daily files (BTCUSDT spot 1h, perp 1h, premium index) are
published (the 2026-11-30 run used local today before the perp file was out, which emptied the H021a universe).
Also runs the P006 unlock-window ledger (scripts/unlock_paper.py) and the P007 new-listing short ledger
(scripts/listing_paper.py) for the same as-of day, the P008–P010 factor books (scripts/age_paper.py) and the
P011/P012 short-variance ledger (scripts/vrp_paper.py).
Usage: python scripts/paper_signals.py [YYYY-MM-DD]
"""
import datetime as dt
import io
import json
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import src  # noqa: F401,E402
from research.experiments.E017_xs_mom_robustness import composite  # noqa: E402
from src.data.binance_archive import fetch, latest_complete_day, remote_path  # noqa: E402
from src.data.store import KCOLS, _to_utc  # noqa: E402
from src.data.xs_panel import ORIGINAL  # noqa: E402
from src.signals.regime import funding_from_premium, funding_interval, lev_from_funding  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "paper"
PERP_MAP = json.loads((ROOT / "data/manifests/spot_perp_map_2026-11-29.json").read_text())["spot_to_perp"]
WINDOW = 130
THRESH = 0.15


def _read(market, dtype, sym, interval, day):
    _, p = remote_path(market, dtype, sym, interval, day, freq="daily")
    if not p.exists():
        return None
    raw = zipfile.ZipFile(p).read(zipfile.ZipFile(p).namelist()[0])
    df = pd.read_csv(io.BytesIO(raw), header=0 if raw[:1].isalpha() else None)
    df.columns = KCOLS[: df.shape[1]]
    df.index = _to_utc(df["open_time"])
    return df[["close", "quote_volume"]].astype(float)


def series(market, dtype, sym, interval, days):
    with ThreadPoolExecutor(16) as ex:
        list(ex.map(lambda d: fetch(market, dtype, sym, interval, d, "daily"), days))
    parts = [x for x in (_read(market, dtype, sym, interval, d) for d in days) if x is not None]
    return pd.concat(parts).sort_index() if parts else None


def daily_close(k):
    c = k.close.copy()
    c.index = c.index + pd.Timedelta(hours=1)
    return c


def run(asof: dt.date):
    if asof >= dt.date(2025, 1, 1):  # funding-interval metadata comes from data/holdout funding files
        with (ROOT / "data/manifests/holdout_access.log").open("a") as fh:
            fh.write(f"{dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')}\tum_*_funding (interval metadata)\tpaper_signals operational use (families already tested)\n")
    days = [(asof - dt.timedelta(days=i)).isoformat() for i in range(WINDOW, 0, -1)]  # completed days before D
    D = pd.Timestamp(asof, tz="UTC")
    # ---------------- regime nowcast
    prem = {}
    for s in sorted(ORIGINAL):
        k = series("um", "premiumIndexKlines", s, "1h", days[-20:])  # 20d: LEV defined for every stagger day
        if k is not None:
            prem[s] = funding_from_premium(k.close, funding_interval(s, asof))
    lev = lev_from_funding(prem)
    lev_D = float(lev.dropna().iloc[-1]) if len(lev.dropna()) else float("nan")
    on = lev >= THRESH
    # ---------------- H021a: X-sectional residual momentum (E018 rules on the original universe)
    spot = {s: series("spot", "klines", s, "1h", days) for s in sorted(ORIGINAL)}
    spot = {s: k for s, k in spot.items() if k is not None and len(k) > 24 * 60}
    P = pd.DataFrame({s: (lambda c: c[c.index.hour == 0])(daily_close(k)) for s, k in spot.items()}).sort_index()
    QV = pd.DataFrame({s: k.quote_volume.resample("1D").sum(min_count=1).shift(1, freq="1D") for s, k in spot.items()}).reindex(P.index)
    age = P.notna().cumsum().where(P.notna(), 0)            # contiguous presence within the window
    R = np.log(P).diff()
    qv30 = QV.rolling(30, min_periods=20).mean()
    elig = (age >= 60) & P.notna() & qv30.notna()
    U = elig & (qv30.where(elig).rank(axis=1, ascending=False) <= 50)
    rb = R["BTCUSDT"]
    beta = R.rolling(60, min_periods=40).cov(rb).div(rb.rolling(60, min_periods=40).var(), axis=0).shift(1)
    E = R - beta.mul(rb, axis=0)
    U["BTCUSDT"] = False
    S = composite(E, U)
    # same-ticker perps only, as in E018 (it matches spot and perp by identical symbol)
    perps_a = {c: series("um", "klines", c, "1h", days[-40:]) for c in S.columns if PERP_MAP.get(c) == c}
    PX = pd.DataFrame({c: (lambda x: x[x.index.hour == 1])(daily_close(k)) for c, k in perps_a.items() if k is not None})
    PX.index = PX.index.floor("1D")
    PX = PX.reindex(S.index)
    page = PX.notna().cumsum().where(PX.notna(), 0)
    cols = [c for c in S.columns if c in PX.columns]
    # live feasibility: day-D 01:00 price is not yet published -> require the perp traded at 01:00 on D-1
    trad = U[cols] & PX[cols].shift(1).notna() & (page[cols].shift(1) >= 30)
    x = S[cols].where(trad).rank(axis=1, pct=True).sub(0.5)
    x = x.sub(x.mean(axis=1), axis=0)
    w = x.div(x.abs().sum(axis=1), axis=0).fillna(0.0)
    hedge = -(w * beta[cols].reindex_like(w).fillna(1.0)).sum(axis=1)
    W = w.copy()
    W["BTCUSDT"] = W.get("BTCUSDT", 0.0) + hedge
    gate = on.reindex(W.index).fillna(False).astype(float)
    W = W.mul(gate, axis=0)
    book_a = (sum(W.shift(k).fillna(0.0) for k in range(7)) / 7).iloc[-1]
    # ---------------- H021b: tail funding book (E009 tail rules)
    allperps = sorted(set(PERP_MAP.values()))
    vol, f24, p1 = {}, {}, {}
    for p in allperps:
        k = series("um", "klines", p, "1h", days[-40:])
        if k is None or len(k) < 24 * 31:
            continue
        vol[p] = k.quote_volume.resample("1D").sum(min_count=1).shift(1, freq="1D")
        c = daily_close(k)
        c = c[c.index.hour == 1]
        c.index = c.index.floor("1D")
        p1[p] = c
        pk = series("um", "premiumIndexKlines", p, "1h", days[-4:])
        if pk is not None:
            fs = funding_from_premium(pk.close, funding_interval(p, asof))
            fs.index = fs.index.floor("h")
            f24[p] = fs.groupby(fs.index.ceil("1D")).sum()
    VQ = pd.DataFrame(vol).rolling(30, min_periods=20).mean()
    F24 = pd.DataFrame(f24).reindex(VQ.index)
    P1 = pd.DataFrame(p1).reindex(VQ.index)
    agep = P1.notna().cumsum()
    elig_b = (agep.shift(1) >= 30) & VQ.notna() & F24.notna() & P1.shift(1).notna() & (VQ > 0)  # D-1 01:00 price (see H021a)
    vr = VQ.where(elig_b).rank(axis=1, ascending=False)
    inU = elig_b & (vr <= 150) & (vr >= 41)
    rc = F24.where(inU).rank(axis=1, pct=True).sub(0.5)
    rc = rc.sub(rc.mean(axis=1), axis=0)
    wb = (-rc.div(rc.abs().sum(axis=1), axis=0)).fillna(0.0).mul(on.reindex(rc.index).fillna(False).astype(float), axis=0)
    book_b = (sum(wb.shift(k).fillna(0.0) for k in range(3)) / 3).iloc[-1]
    # ---------------- outputs
    rec = dict(asof=str(asof), lev=round(lev_D, 4), regime_on=bool(lev_D >= THRESH),
               lev_last7=[round(float(v), 4) for v in lev.dropna().iloc[-7:]],
               h021a_book={k: round(float(v), 5) for k, v in book_a[book_a.abs() > 1e-6].sort_values().items()},
               h021b_book={k: round(float(v), 5) for k, v in book_b[book_b.abs() > 1e-6].sort_values().items()},
               h021a_gross=round(float(book_a.abs().sum()), 4), h021b_gross=round(float(book_b.abs().sum()), 4),
               universe_a=int(trad.iloc[-1].sum()), universe_b=int(inU.iloc[-1].sum()))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{asof}.json").write_text(json.dumps(rec, indent=1))
    with (ROOT / "data/manifests/paper_signals.jsonl").open("a") as fh:
        fh.write(json.dumps({k: v for k, v in rec.items() if not k.endswith("_book")}) + "\n")
    status = [f"# Paper-trading signals — as of {asof} (UTC, built from completed days)", "",
              f"Leverage regime (nowcast): **{lev_D:.1%}/yr → {'ON' if lev_D >= THRESH else 'OFF'}** (threshold 15%).", "",
              f"H021a momentum book: gross {rec['h021a_gross']:.2f}, {len(rec['h021a_book'])} positions (tradable universe {rec['universe_a']}).",
              f"H021b small-perp funding book: gross {rec['h021b_gross']:.2f}, {len(rec['h021b_book'])} positions (universe {rec['universe_b']}).", "",
              "Books are target weights (fraction of capital, + long / - short) for paper tracking only; full detail in "
              f"`data/paper/{asof}.json`. Positions are zero while the regime is OFF."]
    (ROOT / "research/registry/paper_status.md").write_text("\n".join(status), encoding="utf-8")
    print("\n".join(status))
    return rec


CHECKS = [("spot", "klines", "BTCUSDT", "1h"), ("um", "klines", "BTCUSDT", "1h"),
          ("um", "premiumIndexKlines", "BTCUSDT", "1h"), ("spot", "klines", "BTCUSDT", "1d")]

if __name__ == "__main__":
    import traceback
    sys.stdout.reconfigure(encoding="utf-8")
    asof = dt.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else latest_complete_day(CHECKS)
    print(f"=== run {dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')} as-of {asof}")
    try:
        run(asof)
    except Exception:  # noqa: BLE001  keep the unlock ledger running even if the regime books fail
        traceback.print_exc()
    if len(sys.argv) == 1:  # live runs only: a historical as-of must not touch the forward ledger
        try:
            sys.path.insert(0, str(ROOT / "scripts"))
            import unlock_paper
            unlock_paper.run(asof)
        except Exception:  # noqa: BLE001
            traceback.print_exc()
        try:
            import listing_paper
            listing_paper.run(asof)
        except Exception:  # noqa: BLE001
            traceback.print_exc()
        try:
            import age_paper
            age_paper.run(asof)
            age_paper.run(asof, top=50, ledger=age_paper.LEDGER50, label="P009 liquid coin-age book (top-50)")
            age_paper.run(asof, ledger=age_paper.LEDGER_IVOL, label="P010 low-minus-high IVOL book", char="ivol")
        except Exception:  # noqa: BLE001
            traceback.print_exc()
        try:
            import vrp_paper
            vrp_paper.run(asof)
        except Exception:  # noqa: BLE001
            traceback.print_exc()
