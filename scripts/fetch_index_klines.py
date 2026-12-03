"""Download USD-M perp indexPriceKlines (1d) for H109 and store daily index closes split by partition.

Close of the daily bar opening at day D 00:00 is stamped D+1 00:00 (same convention as spot closes in xs_panel).
Output: data/processed/um_index_1d.parquet (<= 2024-12-31 stamps), data/holdout/um_index_1d.parquet (2025-01-01..2026-11-01).
"""
import io
import json
import sys
import zipfile
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.data.binance_archive import fetch_many, months, remote_path  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def first_month(perp):
    for d in ("processed", "holdout"):
        p = ROOT / "data" / d / f"um_{perp}_1h.parquet"
        if p.exists():
            return pd.read_parquet(p, columns=["close"]).index.min().strftime("%Y-%m")
    return None


if __name__ == "__main__":
    pm = json.loads((ROOT / "data/manifests/spot_perp_map_2026-11-29.json").read_text(encoding="utf-8"))["spot_to_perp"]
    perps = sorted({p for p in pm.values() if first_month(p)})
    jobs = []
    for p in perps:
        for m in months(max(first_month(p), "2020-01"), "2026-10"):
            jobs.append(("um", "indexPriceKlines", p, "1d", m, "monthly"))
    print(len(perps), "perps", len(jobs), "files")
    print(fetch_many(jobs, workers=8))
    rows = []
    for (_, dt_, p, iv, m, fq) in jobs:
        _, path = remote_path("um", dt_, p, iv, m, fq)
        if not path.exists():
            continue
        with zipfile.ZipFile(path) as z:
            raw = z.read(z.namelist()[0]).decode()
        df = pd.read_csv(io.StringIO(raw), header=None)
        if not str(df.iloc[0, 0]).isdigit():
            df = df.iloc[1:]
        t = pd.to_datetime(df[0].astype("int64"), unit="ms", utc=True) + pd.Timedelta(days=1)
        rows.append(pd.DataFrame({"perp": p, "date": t.values, "index_close": df[4].astype(float).values}))
    D = pd.concat(rows).drop_duplicates(["perp", "date"]).sort_values(["perp", "date"])
    D["date"] = pd.to_datetime(D.date, utc=True)
    D[D.date <= pd.Timestamp("2025-01-01", tz="UTC")].reset_index(drop=True).to_parquet(ROOT / "data/processed/um_index_1d.parquet")
    H = D[(D.date > pd.Timestamp("2025-01-01", tz="UTC")) & (D.date <= pd.Timestamp("2026-11-01", tz="UTC"))]
    H.reset_index(drop=True).to_parquet(ROOT / "data/holdout/um_index_1d.parquet")
    print("processed", (D.date <= pd.Timestamp("2025-01-01", tz="UTC")).sum(), "holdout", len(H), "perps", D.perp.nunique())
