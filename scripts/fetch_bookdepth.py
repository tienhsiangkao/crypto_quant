"""Download Binance USD-M bookDepth daily files for H058 (BTC/ETH 2023-24) and H059 (listing-event perps, validation).
Only days <= 2024-12-31 are fetched (no holdout data). Usage: python scripts/fetch_bookdepth.py [h058|h059]"""
import datetime as dt
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.data.binance_archive import days, fetch_many  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
LAST = dt.date(2024, 12, 31)


def jobs_h058():
    return [("um", "bookDepth", s, "-", d, "daily") for s in ("BTCUSDT", "ETHUSDT") for d in days("2023-01-01", "2024-12-31")]


def jobs_h059():
    pm = json.loads((ROOT / "data/manifests/spot_perp_map_2026-11-29.json").read_text(encoding="utf-8"))["spot_to_perp"]
    E = pd.read_csv(ROOT / "research/experiments/E044_validation_events.csv")
    E = E[E.perp.astype(str) == "True"]
    out = []
    for r in E.itertuples():
        d0 = pd.Timestamp(r.d0).date()
        p = pm.get(r.ticker, r.ticker)
        for k in (2, 62):
            d = d0 + dt.timedelta(days=k)
            if d <= LAST:
                out.append(("um", "bookDepth", p, "-", d.isoformat(), "daily"))
    return out


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "h058"
    J = jobs_h058() if which == "h058" else jobs_h059()
    print(which, len(J), "files")
    print(fetch_many(J, workers=8))
