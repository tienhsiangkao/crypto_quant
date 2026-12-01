"""P008 paper test: monthly coin-age book, long the oldest / short the youngest quintile of the top-200
(research/registry/PROSPECTIVE.md P008). No orders are placed.

Each run (as-of day D): if a month start M <= D has no book yet and prices at M exist, form it (universe = the
top-200 basket rules of scripts/unlock_paper.py; age = days since the first Binance spot kline, from processed
files or, for coins listed after 2026-10, the public market-data mirror). When D reaches the next month start,
mark the book: simple returns per leg (equal weight), spread = long - short, 15 bp per side on turnover.
Output: research/registry/age_paper_ledger.csv, research/registry/age_paper_status.md.
Usage: python scripts/age_paper.py [YYYY-MM-DD]   (normally called from scripts/paper_signals.py)
"""
import datetime as dt
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import src  # noqa: F401,E402
import unlock_paper as UP  # noqa: E402
from src.data.binance_archive import latest_complete_day  # noqa: E402
from src.data.store import HOLD, PROC  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "research/registry/age_paper_ledger.csv"
LEDGER50 = ROOT / "research/registry/age_paper_top50_ledger.csv"
LEDGER_IVOL = ROOT / "research/registry/ivol_paper_ledger.csv"
START = pd.Timestamp("2026-12-01", tz="UTC")
COST = 0.0015


def first_listing(sym):
    for root in (PROC, HOLD):
        f = root / f"spot_{sym}_1h.parquet"
        if f.exists():
            return pd.read_parquet(f, columns=["close"]).index[0].floor("1D")
    try:
        import listing_paper
        return listing_paper.first_day(sym)
    except Exception:  # noqa: BLE001
        return None


def ivol_at(R, mkt, M, univ):
    """P010: std of residuals of daily log returns on the EW market over the 30 days before M (>= 20 days)."""
    past = R.loc[(R.index > M - pd.Timedelta(days=30)) & (R.index <= M)]
    m = mkt.loc[past.index]
    out = {}
    for s in univ:
        y = past[s]
        ok = y.notna() & m.notna()
        if ok.sum() >= 20:
            b = np.polyfit(m[ok], y[ok], 1)
            out[s] = float((y[ok] - np.polyval(b, m[ok])).std())
    return pd.Series(out)


def run(asof: dt.date, top=200, ledger=None, label="P008 coin-age book", char="age"):
    ledger = ledger or LEDGER
    D = pd.Timestamp(asof, tz="UTC")
    L = pd.read_csv(ledger) if ledger.exists() else pd.DataFrame(columns=["month", "long", "short", "status", "long_ret", "short_ret", "spread", "turnover", "net"])
    L["month"] = pd.to_datetime(L["month"], utc=True)
    P, QV = UP.panel(UP.UNIV, asof)
    Rm, mkt, _, _ = UP.market(P, QV)
    U = UP.market.U
    if top < 200:                                   # P009: top-N by 30-day volume within the basket universe
        rk = QV.rolling(30, min_periods=20).mean().shift(0).where(U).rank(axis=1, ascending=False)
        U = U & (rk <= top)
    months = [m for m in pd.date_range(START, D, freq="MS", tz="UTC")]
    for M in months:
        if (L.month == M).any() or M not in U.index:
            continue
        univ = list(U.columns[U.loc[M]])
        if char == "ivol":                          # long low IVOL / short high IVOL == rank of -IVOL
            a = -ivol_at(Rm, mkt, M, univ)
        else:
            a = pd.Series({s: (M - f).days for s in univ if (f := first_listing(s)) is not None})
        q = a.rank(pct=True)
        L = pd.concat([L, pd.DataFrame([dict(month=M, long=" ".join(sorted(a.index[q > 0.8])), short=" ".join(sorted(a.index[q <= 0.2])),
                                             status="open")])], ignore_index=True)
    L = L.sort_values("month").reset_index(drop=True)
    prev = None
    for i in L.index:
        r = L.loc[i]
        nxt = r.month + pd.offsets.MonthBegin(1)
        longs, shorts = str(r.long).split(), str(r.short).split()
        w = {**{k: 1 / len(longs) for k in longs}, **{k: -1 / len(shorts) for k in shorts}}
        if r.status == "open" and D >= nxt and nxt in P.index:
            def leg(names):
                rets = [float(P[s].loc[:nxt].dropna().iloc[-1] / P.at[r.month, s] - 1) for s in names
                        if s in P.columns and np.isfinite(P.at[r.month, s])]
                return float(np.mean(rets)) if rets else np.nan
            lr, sr = leg(longs), leg(shorts)
            turn = sum(abs(w.get(k, 0) - (prev or {}).get(k, 0)) for k in set(w) | set(prev or {}))
            L.loc[i, ["status", "long_ret", "short_ret", "spread", "turnover", "net"]] = [
                "closed", round(lr, 6), round(sr, 6), round(lr - sr, 6), round(turn, 3), round(lr - sr - COST * turn, 6)]
        prev = w
    out = L.copy()
    out["month"] = out["month"].dt.strftime("%Y-%m-%d")
    out.to_csv(ledger, index=False)
    cl = L[L.status == "closed"]
    net = cl.net.astype(float)
    lines = [f"# {label} — as of {asof} (UTC)", "",
             f"Months scored: **{len(cl)} / 18**. " + (f"Mean net spread {net.mean():+.2%}/month, t {net.mean() / net.std(ddof=1) * np.sqrt(len(net)):.2f}, worst {net.min():+.2%}."
                                                       if len(cl) > 1 else ""), ""]
    for r in L.tail(3).itertuples():
        lines.append(f"* {r.month:%Y-%m}: {r.status}; long {len(str(r.long).split())}, short {len(str(r.short).split())}"
                     + (f"; spread {float(r.spread):+.2%}, net {float(r.net):+.2%}" if r.status == "closed" else ""))
    lines += ["", f"Ledger: `{ledger.relative_to(ROOT).as_posix()}`. Rules: PROSPECTIVE.md P008 / P009."]
    status = ROOT / ("research/registry/ivol_paper_status.md" if char == "ivol" else
                     "research/registry/age_paper_status.md" if top == 200 else "research/registry/age_paper_top50_status.md")
    status.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    a = dt.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else latest_complete_day([("spot", "klines", "BTCUSDT", "1d")])
    run(a)
    run(a, top=50, ledger=LEDGER50, label="P009 liquid coin-age book (top-50)")
    run(a, ledger=LEDGER_IVOL, label="P010 low-minus-high IVOL book", char="ivol")
