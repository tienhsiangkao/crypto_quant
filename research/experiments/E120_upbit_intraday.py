"""E120 — H107 (design): does the Upbit giveback start within the listing day? Discovery + validation events only.

Listing hours: data/raw/upbit/upbit_listing_hour_disc_val.txt (first 60-minute KRW candle, UTC). Reproduce:
python -m research.experiments.E120_upbit_intraday
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E095_pump_reversal import H, load

ROOT = Path(__file__).resolve().parents[2]


def run():
    hours = {b: pd.Timestamp(h + ":00", tz="UTC") for b, h in
             (x.split(":", 1) for x in (ROOT / "data/raw/upbit/upbit_listing_hour_disc_val.txt").read_text(encoding="utf-8").strip().split(","))}
    E = pd.concat([pd.read_csv(ROOT / f"research/experiments/E112_{p}_events.csv") for p in ("discovery", "validation")])
    btc = np.log(load("spot_BTCUSDT_1h.parquet", False, ["close"]).close)
    rows = []
    for r in E.itertuples():
        b = r.sym[:-4]
        L = hours.get(b)
        if L is None or L.hour > 21:
            continue
        c = np.log(load(f"spot_{r.sym}_1h.parquet", False, ["close"]).close)
        ab = c - btc.reindex(c.index)                   # log price relative to BTC; bar index = open time, value = close
        end0 = L.normalize() + pd.Timedelta(hours=23)   # bar 23:00 closes at 24:00 UTC of day 0
        g = lambda t: ab.get(t, np.nan)
        rows.append(dict(sym=r.sym, d0=r.d0[:10], L=L.hour,
                         drift=g(end0) - g(L + H),                       # close of L+1 -> 24:00 day 0
                         spike=g(L + H) - g(L - H),                      # close of L-1 -> close of L+1
                         pre=g(L - H) - g(L.normalize() - H),            # day-0 open (close of 23:00 prior day) -> close of L-1
                         day0=r.day0, car5=r.car5))
    D = pd.DataFrame(rows)
    D.to_csv(ROOT / "research/experiments/E120_events.csv", index=False)
    x = D.groupby("d0").drift.mean().dropna()
    t = float(x.mean() / x.std(ddof=1) * np.sqrt(len(x)))
    res = {"events": len(D), "days": len(x), "listing_hour_utc": D.L.value_counts().sort_index().to_dict(),
           "drift_L1_to_close": dict(mean_pct=round(float(D.drift.mean() * 100), 2), median_pct=round(float(D.drift.median() * 100), 2),
                                     share_neg=round(float((D.drift < 0).mean()), 3), t_day=round(t, 2)),
           "spike_Lm1_to_L1": dict(mean_pct=round(float(D.spike.mean() * 100), 2), median_pct=round(float(D.spike.median() * 100), 2)),
           "pre_listing_same_day": dict(mean_pct=round(float(D.pre.mean() * 100), 2)),
           "share_of_peak_reversed_by_close": round(float((-D.drift / (D.pre + D.spike)).median()), 3),
           "combined_entry_L1_to_day5": dict(mean_pct=round(float((D.drift + D.car5).mean() * 100), 2),
                                             vs_daily_entry_pct=round(float(D.car5.mean() * 100), 2)),
           "pass": bool(D.drift.mean() < 0 and t <= -2.0)}
    print(json.dumps(res, indent=1, default=str))
    (ROOT / "research/experiments/E120_results.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    run()
