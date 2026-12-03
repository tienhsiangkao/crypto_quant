"""Download Binance USD-M bookDepth daily files for H058 (BTC/ETH 2023-24) and H059 (listing-event perps, validation) and H105 (Upbit listing perps, validation).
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


def jobs_h105():
    """Upbit listing events (E112 validation): entry day 0+1, exit day 0+6 (H105)."""
    E = pd.read_csv(ROOT / "research/experiments/E112_validation_events.csv")
    pm = json.loads((ROOT / "data/manifests/spot_perp_map_2026-11-29.json").read_text(encoding="utf-8"))["spot_to_perp"]
    out = []
    for r in E[E.short5_net.notna()].itertuples():
        d0 = pd.Timestamp(r.d0).date()
        for k in (1, 6):
            d = d0 + dt.timedelta(days=k)
            if d <= LAST:
                out.append(("um", "bookDepth", pm.get(r.sym, r.sym), "-", d.isoformat(), "daily"))
    return out


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "h058"
    J = {"h058": jobs_h058, "h059": jobs_h059, "h105": jobs_h105}[which]()
    print(which, len(J), "files")
    print(fetch_many(J, workers=8))
