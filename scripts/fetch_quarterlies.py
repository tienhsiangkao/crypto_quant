"""Download daily klines for every Binance USD-M BTC/ETH quarterly contract expiring 2020-09..2024-12 (H089).

Only months <= 2024-12 are requested (validation boundary). Reproduce: python scripts/fetch_quarterlies.py
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.data.binance_archive import fetch_many  # noqa: E402


def expiries():
    out = []
    for m in pd.date_range("2020-09-01", "2024-12-01", freq="QS-MAR"):
        last = (m + pd.offsets.MonthEnd(0))
        fri = last - pd.Timedelta(days=(last.weekday() - 4) % 7)
        out.append(fri)
    return out


if __name__ == "__main__":
    jobs = []
    for e in expiries():
        for c in ("BTCUSDT", "ETHUSDT"):
            sym = f"{c}_{e.strftime('%y%m%d')}"
            for p in pd.period_range(e - pd.DateOffset(months=7), e, freq="M"):
                if p <= pd.Period("2024-12", "M"):
                    jobs.append(("um", "klines", sym, "1d", str(p)))
    print(len(jobs), fetch_many(jobs, workers=8))
