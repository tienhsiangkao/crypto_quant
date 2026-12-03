"""E121 — H108: Upbit investment-warning designations knock the coin down on Binance; does the drop reverse in five days?

Events: data/raw/upbit/upbit_warning_designations.txt ("id|first_listed_at (KST)|TICKERS|source", one notice per line).
Reproduce: python -m research.experiments.E121_upbit_warning discovery|validation|holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E095_pump_reversal import H, load
from research.experiments.E109_coinbase_listing import daily_close
from src.data.store import LOG
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2019-01-01", "2022-11-30"), "validation": ("2023-01-01", "2024-11-30"), "holdout": ("2025-01-01", "2026-09-30")}
GATE = {"discovery": (2.0, 8), "validation": (1.65, 6), "holdout": (1.65, 1)}
D1 = pd.Timedelta(days=1)
STABLE = {"USDT", "USDC", "USDS", "USD1", "USDE", "DAI", "TUSD", "FDUSD"}


def events():
    out = []
    for line in (ROOT / "data/raw/upbit/upbit_warning_designations.txt").read_text(encoding="utf-8").strip().splitlines():
        _, ts, tk, _ = line.split("|")
        T = pd.Timestamp(ts).tz_convert("UTC")
        out += [(b, T) for b in tk.split() if b not in STABLE]
    E = pd.DataFrame(out, columns=["base", "T"]).sort_values("T")
    keep, last = [], {}
    for r in E.itertuples():                                  # same coin within 60 days of an earlier event: first only
        if r.base in last and r.T - last[r.base] < pd.Timedelta(days=60):
            continue
        last[r.base] = r.T
        keep.append(r.Index)
    return E.loc[keep]


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_*_1h (Upbit-warned coins)\tH108b final holdout test (registry)\n")
    btc = daily_close("spot_BTCUSDT_1h.parquet", ho)
    btch = np.log(load("spot_BTCUSDT_1h.parquet", ho, ["close"]).close)
    rows, skipped = [], 0
    for r in events().itertuples():
        d0 = r.T.normalize()
        if not (lo <= d0 <= hi):
            continue
        sym = f"{r.base}USDT"
        c = daily_close(f"spot_{sym}_1h.parquet", ho)
        if c is None or c.index[0] > d0 - 60 * D1:
            skipped += 1
            continue
        t = {k: d0 + (k + 1) * D1 for k in (-1, 0, 5, 30)}
        p = {k: c.get(v, np.nan) for k, v in t.items()}
        q = {k: btc.get(v, np.nan) for k, v in t.items()}
        if not (np.isfinite(p[0]) and np.isfinite(p[5])):
            skipped += 1
            continue
        lr = lambda a, z: float(np.log(p[z] / p[a]) - np.log(q[z] / q[a])) if np.isfinite(p[a]) and np.isfinite(p[z]) else np.nan
        hc = np.log(load(f"spot_{sym}_1h.parquet", ho, ["close"]).close)
        ab = hc - btch.reindex(hc.index)
        Th = r.T.floor("1h")                                  # bar containing the notice; T+1h = close of the next bar
        intraday = ab.get(d0 + pd.Timedelta(hours=23), np.nan) - ab.get(Th + H, np.nan) if r.T.hour <= 21 else np.nan
        hp = load(f"spot_{sym}_1h.parquet", ho, ["close"]).close
        bp = load("spot_BTCUSDT_1h.parquet", ho, ["close"]).close
        e0, e1 = Th + H, d0 + pd.Timedelta(hours=23)
        short_intra = (-(hp.get(e1, np.nan) / hp.get(e0, np.nan) - 1) + (bp.get(e1, np.nan) / bp.get(e0, np.nan) - 1) - 0.003
                       if r.T.hour <= 21 else np.nan)
        rows.append(dict(sym=sym, T=r.T, d0=d0, car5=lr(0, 5), car30=lr(0, 30), day0=lr(-1, 0), intraday=float(intraday),
                         short_intra=float(short_intra),
                         long_net=float(p[5] / p[0] - 1 - (q[5] / q[0] - 1) - 0.003)))
    D = pd.DataFrame(rows)
    D.to_csv(ROOT / f"research/experiments/E121_{partition}_events.csv", index=False)

    def st(col):
        x = D.groupby(D.d0)[col].mean().dropna()
        return dict(events=int(D[col].notna().sum()), days=len(x), mean_pct=round(float(D[col].mean() * 100), 2),
                    median_pct=round(float(D[col].median() * 100), 2), share_pos=round(float((D[col] > 0).mean()), 3),
                    t=round(float(nw_tstat(x.values, 5)), 2) if len(x) > 5 else None)
    res = {"partition": partition, "events": len(D), "skipped": skipped}
    if len(D):
        res.update(primary_car5=st("car5"), day0=st("day0"), intraday_T1_to_close=st("intraday"), car30=st("car30"),
                   long_hedged_5d_net=dict(n=len(D), mean_pct=round(float(D.long_net.mean() * 100), 2),
                                           median_pct=round(float(D.long_net.median() * 100), 2),
                                           worst_pct=round(float(D.long_net.min() * 100), 1), hit=round(float((D.long_net > 0).mean()), 3)),
                   symbols=sorted(D.sym.str[:-4]))
        si = D.short_intra.dropna()
        res["H108b_short_intraday_net"] = dict(n=len(si), mean_pct=round(float(si.mean() * 100), 2), median_pct=round(float(si.median() * 100), 2),
                                               worst_pct=round(float(si.min() * 100), 1), hit=round(float((si > 0).mean()), 3))
        ip = res["intraday_T1_to_close"]
        g2 = -2.0 if partition == "validation" else -1.65
        res["H108b_pass"] = bool(ip["mean_pct"] < 0 and ip["t"] is not None and ip["t"] <= g2 and ip["events"] >= (6 if partition == "validation" else 1))
    g, mn = GATE[partition]
    pc = res.get("primary_car5", {})
    if len(D) < mn:
        res["verdict"] = "insufficient events"
    else:
        res["pass"] = bool(pc["mean_pct"] > 0 and pc["t"] is not None and pc["t"] >= g)
    print(json.dumps(res, indent=1, default=str))
    (ROOT / f"research/experiments/E121_{partition}_results.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
