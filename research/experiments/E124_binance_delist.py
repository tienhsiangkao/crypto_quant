"""E124 — H111: after Binance announces a spot delisting, does the coin keep falling until removal? (spec: REGISTRY H111).

Events: data/raw/binance/binance_spot_delist_announcements.txt ("id|publish UTC|delist date|COINS").
Reproduce: python -m research.experiments.E124_binance_delist discovery|validation|holdout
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
from src.data.store import HOLD, LOG, PROC
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2017-01-01", "2022-11-30"), "validation": ("2023-01-01", "2024-11-30"), "holdout": ("2025-01-01", "2026-09-30")}
GATE = {"discovery": (-2.0, 10), "validation": (-1.65, 10), "holdout": (-1.65, 10)}
D1 = pd.Timedelta(days=1)
STABLE = {"USDP", "SUSD", "IDRT", "VAI", "RENBTC"}


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot/um 1h (Binance-delisted coins)\tH111v final holdout test (registry; the 2026-12-03 run was logged as H111)\n")
    btc = daily_close("spot_BTCUSDT_1h.parquet", ho)
    btch = np.log(load("spot_BTCUSDT_1h.parquet", ho, ["close"]).close)
    rows, skipped = [], []
    for line in (ROOT / "data/raw/binance/binance_spot_delist_announcements.txt").read_text(encoding="utf-8").strip().splitlines():
        aid, ts, dd, coins = line.split("|")
        if dd == "NA":
            continue
        T = pd.Timestamp(ts, tz="UTC")
        d0, ddel = T.normalize(), pd.Timestamp(dd, tz="UTC")
        if not (lo <= d0 <= hi) or ddel < d0 + 6 * D1:
            continue
        for b in coins.split():
            if b in STABLE:
                continue
            sym = f"{b}USDT"
            c = daily_close(f"spot_{sym}_1h.parquet", ho)
            if c is None or c.index[0] > d0 - 60 * D1:
                skipped.append(b)
                continue
            t = {k: d0 + (k + 1) * D1 for k in (-1, 0, 5)}
            p = {k: c.get(v, np.nan) for k, v in t.items()}
            q = {k: btc.get(v, np.nan) for k, v in t.items()}
            if not (np.isfinite(p[0]) and np.isfinite(p[5])):
                skipped.append(b)
                continue
            lr = lambda a, z: float(np.log(p[z] / p[a]) - np.log(q[z] / q[a])) if np.isfinite(p[a]) and np.isfinite(p[z]) else np.nan
            hc = np.log(load(f"spot_{sym}_1h.parquet", ho, ["close"]).close)
            ab = hc - btch.reindex(hc.index)
            Th = T.floor("1h")
            g = lambda x: ab.get(x, np.nan)
            last = ab.loc[:ddel - pd.Timedelta(hours=1)].dropna()
            row = dict(aid=aid, sym=sym, T=T, d0=d0, car5=lr(0, 5), day0=lr(-1, 0),
                       announce=float(g(Th + H) - g(Th - H)),
                       intraday=float(g(d0 + pd.Timedelta(hours=23)) - g(Th + H)) if T.hour <= 21 else np.nan,
                       to_removal=float(last.iloc[-1] - g(d0 + pd.Timedelta(hours=23))) if len(last) else np.nan)
            perp = PERP_MAP.get(sym)
            pk = daily_close(f"um_{perp}_1h.parquet", ho) if perp else None
            if pk is not None and t[0] in pk.index and t[5] in pk.index and np.isfinite(pk[t[0]]) and np.isfinite(pk[t[5]]):
                fparts = [pd.read_parquet(r / f"um_{perp}_funding.parquet").funding_rate for r in ((PROC, HOLD) if ho else (PROC,))
                          if (r / f"um_{perp}_funding.parquet").exists()]
                fr = pd.concat(fparts) if fparts else pd.Series(dtype=float)
                fund = float(fr[(fr.index > t[0]) & (fr.index <= t[5])].sum())
                row["short_net"] = -(pk[t[5]] / pk[t[0]] - 1) + (q[5] / q[0] - 1) + fund - 0.003
            rows.append(row)
    D = pd.DataFrame(rows)
    D.to_csv(ROOT / f"research/experiments/E124_{partition}_events.csv", index=False)

    def st(col):
        x = D.groupby("aid")[col].mean().dropna()
        return dict(events=int(D[col].notna().sum()), announcements=len(x), mean_pct=round(float(D[col].mean() * 100), 2),
                    median_pct=round(float(D[col].median() * 100), 2), share_neg=round(float((D[col] < 0).mean()), 3),
                    t=round(float(nw_tstat(x.values, 5)), 2) if len(x) > 5 else None)
    res = {"partition": partition, "events": len(D), "skipped_no_usdt_spot": sorted(set(skipped))}
    if len(D):
        res.update(primary_car5=st("car5"), announce_hour=st("announce"), intraday_T1_to_close=st("intraday"), day0=st("day0"),
                   day0_close_to_removal=st("to_removal"), symbols=sorted(D.sym.str[:-4]))
        if "short_net" in D:
            s = D.short_net.dropna()
            res["perp_short_5d"] = dict(n=len(s), mean_pct=round(float(s.mean() * 100), 2), median_pct=round(float(s.median() * 100), 2),
                                        worst_pct=round(float(s.min() * 100), 1), hit=round(float((s > 0).mean()), 3)) if len(s) else {"n": 0}
    g_, mn = GATE[partition]
    if len(D) < mn:
        res["verdict"] = "insufficient events (inconclusive -> prospective; holdout not read)"
    else:
        pc = res["primary_car5"]
        res["pass"] = bool(pc["mean_pct"] < 0 and pc["t"] is not None and pc["t"] <= g_)
    print(json.dumps(res, indent=1, default=str))
    (ROOT / f"research/experiments/E124_{partition}_results.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
