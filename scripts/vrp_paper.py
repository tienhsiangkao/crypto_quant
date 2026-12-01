"""P011 / P012 paper test: monthly short 30-day BTC / ETH variance, net of option costs (research/registry/PROSPECTIVE.md).
No options are traded; the payoff is a variance-swap proxy computed from public archive data.

For each month start M >= START (00:00 UTC): implied variance = (BVOL_M / 100)^2 from the first record of the BVOLIndex daily
file of day M; realized = 365 x mean of r^2 over days M+1..M+30 (r = daily log change of the spot price at 00:00 UTC, from
spot 1d klines); cost = 2 x (BVOL_M/100) x 0.0163; net = implied - realized - cost. A month is marked once day M+30's price is
published. Output: research/registry/vrp_paper_ledger.csv, research/registry/vrp_paper_status.md.
Usage: python scripts/vrp_paper.py [YYYY-MM-DD]   (normally called from scripts/paper_signals.py)
"""
import datetime as dt
import io
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import src  # noqa: F401,E402
from src.data.binance_archive import fetch, latest_complete_day, remote_path  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "research/registry/vrp_paper_ledger.csv"
STATUS = ROOT / "research/registry/vrp_paper_status.md"
START = pd.Timestamp("2026-12-01", tz="UTC")
COST_VP = 0.0163
ASSETS = {"P011": ("BTCBVOLUSDT", "BTCUSDT"), "P012": ("ETHBVOLUSDT", "ETHUSDT")}


def bvol_at(idx, day):
    if fetch("option", "BVOLIndex", idx, None, day.strftime("%Y-%m-%d"), "daily") in ("missing",):
        return np.nan
    p = remote_path("option", "BVOLIndex", idx, None, day.strftime("%Y-%m-%d"), "daily")[1]
    z = zipfile.ZipFile(p)
    x = pd.read_csv(io.BytesIO(z.read(z.namelist()[0])), usecols=["calc_time", "index_value"], nrows=50)
    t0 = pd.Timestamp(int(x.calc_time.iloc[0]), unit="ms", tz="UTC")
    return float(x.index_value.iloc[0]) if t0 < day + pd.Timedelta(hours=1) else np.nan


def price_0utc(sym, day):
    """Price at 00:00 UTC of `day` = close of the 1d bar that opened on day-1."""
    prev = (day - pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    if fetch("spot", "klines", sym, "1d", prev, "daily") == "missing":
        return np.nan
    p = remote_path("spot", "klines", sym, "1d", prev, "daily")[1]
    z = zipfile.ZipFile(p)
    raw = z.read(z.namelist()[0])
    df = pd.read_csv(io.BytesIO(raw), header=0 if raw[:1].isalpha() else None)
    return float(df.iloc[0, 4])


def run(asof: dt.date, start=START, ledger=LEDGER, status=STATUS):
    D = pd.Timestamp(asof, tz="UTC")
    cols = ["test", "asset", "month", "bvol", "status", "rv", "gross", "cost", "net", "volpts"]
    L = pd.read_csv(ledger) if ledger.exists() else pd.DataFrame(columns=cols)
    L["month"] = pd.to_datetime(L["month"], utc=True)
    for test, (idx, sym) in ASSETS.items():
        for M in pd.date_range(start, D, freq="MS", tz="UTC"):
            if ((L.test == test) & (L.month == M)).any():
                continue
            bv = bvol_at(idx, M)
            if np.isfinite(bv):
                L = pd.concat([L, pd.DataFrame([dict(test=test, asset=sym, month=M, bvol=bv, status="open")])], ignore_index=True)
        for i in L.index[(L.test == test) & (L.status == "open")]:
            M = L.at[i, "month"]
            end = M + pd.Timedelta(days=30)
            if D < end + pd.Timedelta(days=1):
                continue
            px = np.array([price_0utc(sym, M + pd.Timedelta(days=k)) for k in range(31)])
            if not np.isfinite(px).all():
                continue
            r = np.diff(np.log(px))
            rv = float(365 * np.mean(r ** 2))
            iv = (float(L.at[i, "bvol"]) / 100) ** 2
            cost = 2 * float(L.at[i, "bvol"]) / 100 * COST_VP
            L.loc[i, ["status", "rv", "gross", "cost", "net", "volpts"]] = [
                "closed", round(rv, 6), round(iv - rv, 6), round(cost, 6), round(iv - rv - cost, 6), round(float(L.at[i, "bvol"]) - 100 * np.sqrt(rv), 2)]
    L = L.sort_values(["test", "month"]).reset_index(drop=True)
    out = L.copy()
    out["month"] = out["month"].dt.strftime("%Y-%m-%d")
    out.to_csv(ledger, index=False)
    lines = [f"# P011 / P012 short-variance paper tests — as of {asof} (UTC)", ""]
    for test, (_, sym) in ASSETS.items():
        cl = L[(L.test == test) & (L.status == "closed")]
        net = cl.net.astype(float)
        lines.append(f"* **{test} ({sym})**: months scored {len(cl)} / 24" + (
            f"; mean net {net.mean():+.4f} (variance units), t {net.mean() / net.std(ddof=1) * np.sqrt(len(net)):.2f}, worst {net.min():+.4f}, "
            f"mean {cl.volpts.astype(float).mean():+.1f} vol points gross" if len(cl) > 1 else ""))
        op = L[(L.test == test) & (L.status == "open")]
        if len(op):
            lines.append(f"  open: " + ", ".join(f"{m:%Y-%m} (BVOL {b:.1f})" for m, b in zip(op.month, op.bvol.astype(float))))
    lines += ["", f"Ledger: `{ledger.name}`. Rules: PROSPECTIVE.md P011 / P012."]
    status.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    a = dt.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else latest_complete_day([("spot", "klines", "BTCUSDT", "1d")])
    run(a)
