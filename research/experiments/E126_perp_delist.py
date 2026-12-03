"""E126 — H113: when Binance delists a coin's USDT perp but keeps spot, does the coin rise? (spec: REGISTRY H113).

Events: data/raw/binance/binance_futures_delist_notices.txt ("id|publish UTC|removal UTC|USDT perps").
Reproduce: python -m research.experiments.E126_perp_delist discovery|validation|holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E044_listing_drift import PERP_MAP
from research.experiments.E095_pump_reversal import H, load
from research.experiments.E109_coinbase_listing import daily_close
from src.data.store import LOG

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2017-01-01", "2022-12-31"), "validation": ("2023-01-01", "2024-11-30"), "holdout": ("2025-01-01", "2026-09-30")}
GATE = {"discovery": 2.0, "validation": 1.65, "holdout": 1.65}
MIN_NOTICES = 8
D1 = pd.Timedelta(days=1)


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot 1h (perp-delisted coins)\tH113 final holdout test (registry)\n")
    inv = {v: k for k, v in PERP_MAP.items()}
    dl = {}
    for line in (ROOT / "data/raw/binance/binance_spot_delist_announcements.txt").read_text(encoding="utf-8").strip().splitlines():
        _, ts, _, cs = line.split("|")
        for b in cs.split():
            dl.setdefault(f"{b}USDT", []).append(pd.Timestamp(ts, tz="UTC").normalize())
    btc = daily_close("spot_BTCUSDT_1h.parquet", ho)
    btch = np.log(load("spot_BTCUSDT_1h.parquet", ho, ["close"]).close)
    rows, notes = [], {"no_spot": [], "spot_delist_pm30": []}
    for line in (ROOT / "data/raw/binance/binance_futures_delist_notices.txt").read_text(encoding="utf-8").strip().splitlines():
        aid, ts, rm, perps = line.split("|")
        T = pd.Timestamp(ts, tz="UTC")
        d0 = T.normalize()
        if not (lo <= d0 <= hi) or not perps:
            continue
        for p in perps.split():
            sym = inv.get(p, p)
            if any(abs((x - d0).days) <= 30 for x in dl.get(sym, [])):
                notes["spot_delist_pm30"].append(sym)
                continue
            c = daily_close(f"spot_{sym}_1h.parquet", ho)
            t = {k: d0 + (k + 1) * D1 for k in (-1, 0, 5, 30)}
            if c is None or c.index[0] > d0 - 60 * D1 or not all(np.isfinite(c.get(t[k], np.nan)) for k in (0, 5)):
                notes["no_spot"].append(sym)
                continue
            pp = {k: c.get(v, np.nan) for k, v in t.items()}
            q = {k: btc.get(v, np.nan) for k, v in t.items()}
            lr = lambda a, z: float(np.log(pp[z] / pp[a]) - np.log(q[z] / q[a])) if np.isfinite(pp[a]) and np.isfinite(pp[z]) else np.nan
            hc = np.log(load(f"spot_{sym}_1h.parquet", ho, ["close"]).close)
            ab = hc - btch.reindex(hc.index)
            Th = T.floor("1h")
            g = lambda x: ab.get(x, np.nan)
            R = pd.Timestamp(rm, tz="UTC").floor("1h") if rm != "NA" else None
            to_rm = float(g(R - H) - g(d0 + pd.Timedelta(hours=23))) if R is not None and R > d0 + D1 else np.nan
            rows.append(dict(aid=aid, sym=sym, d0=d0, car5=lr(0, 5), car30=lr(0, 30), day0=lr(-1, 0),
                             notice_hour=float(g(Th + H) - g(Th - H)), to_removal=to_rm))
    D = pd.DataFrame(rows)
    D.to_csv(ROOT / f"research/experiments/E126_{partition}_events.csv", index=False)

    def st(col):
        x = D.groupby("aid")[col].mean().dropna()
        return dict(coins=int(D[col].notna().sum()), notices=len(x), mean_pct=round(float(x.mean() * 100), 2),
                    coin_mean_pct=round(float(D[col].mean() * 100), 2), share_pos=round(float((D[col] > 0).mean()), 3),
                    t=round(float(x.mean() / x.std(ddof=1) * np.sqrt(len(x))), 2) if len(x) > 2 else None)
    res = {"partition": partition, "coins": len(D), "notes": {k: sorted(set(v)) for k, v in notes.items()}}
    if len(D):
        res.update(primary_car5=st("car5"), notice_hour=st("notice_hour"), day0=st("day0"), to_removal=st("to_removal"),
                   car30=st("car30"), symbols=sorted(D.sym.str[:-4]))
        pc = res["primary_car5"]
        if pc["notices"] < MIN_NOTICES:
            res["verdict"] = f"inconclusive: {pc['notices']} notices < {MIN_NOTICES} (prospective; holdout not read)"
        else:
            res["pass"] = bool(pc["mean_pct"] > 0 and pc["t"] >= GATE[partition])
    print(json.dumps(res, indent=1, default=str))
    (ROOT / f"research/experiments/E126_{partition}_results.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
