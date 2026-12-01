"""Acquire Binance ETH BVOL index daily files (per-second) and store the 00:00 UTC value per day
(data/processed/option_ETHBVOL_daily.parquet before 2025; data/holdout/... from 2025). Idempotent."""
import io
import json
import sys
import zipfile
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.data.binance_archive import days, fetch_many, remote_path  # noqa: E402
from src.data.store import HOLD, HOLDOUT_START, PROC  # noqa: E402

D = days("2023-06-20", "2024-12-31")   # H063: no holdout files
print(fetch_many([("option", "BVOLIndex", "ETHBVOLUSDT", None, d, "daily") for d in D], workers=16), flush=True)
rows = []
for d in D:
    p = remote_path("option", "BVOLIndex", "ETHBVOLUSDT", None, d, "daily")[1]
    if not p.exists():
        continue
    z = zipfile.ZipFile(p)
    x = pd.read_csv(io.BytesIO(z.read(z.namelist()[0])), usecols=["calc_time", "index_value"], nrows=600)
    rows.append((pd.Timestamp(int(x.calc_time.iloc[0]), unit="ms", tz="UTC"), float(x.index_value.iloc[0])))
s = pd.DataFrame(rows, columns=["time", "bvol"]).set_index("time")
s[s.index < HOLDOUT_START].to_parquet(PROC / "option_ETHBVOL_daily.parquet")
s[s.index >= HOLDOUT_START].to_parquet(HOLD / "option_ETHBVOL_daily.parquet")
print(len(s), "days", json.dumps({"first": str(s.index[0]), "last": str(s.index[-1])}), flush=True)
