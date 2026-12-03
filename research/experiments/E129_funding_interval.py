"""E129 — H116: after Binance shortens a perp's funding interval (capped funding), does the crowded side lose? (spec: REGISTRY H116).

Reproduce: python -m research.experiments.E129_funding_interval validation|holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E095_pump_reversal import H, load
from src.data.store import HOLD, LOG, PROC
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
WIN = {"validation": ("2023-01-01", "2024-11-30"), "holdout": ("2025-01-01", "2026-09-30")}
GATE = {"validation": 2.0, "holdout": 1.65}


def funding(name, ho):
    parts = [pd.read_parquet(r / name) for r in ((PROC, HOLD) if ho else (PROC,)) if (r / name).exists()]
    if not parts:
        return None
    f = pd.concat(parts)
    return f[~f.index.duplicated()].sort_index()


def run(partition="validation"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tum_*_funding + um_*_1h\tH116 final holdout test (registry)\n")
    names = sorted({f.name for d in ((PROC, HOLD) if ho else (PROC,)) for f in d.glob("um_*USDT_funding.parquet")})
    btc = np.log(load("um_BTCUSDT_1h.parquet", ho, ["close"]).close)
    rows = []
    for name in names:
        perp = name.split("_")[1]
        if perp == "BTCUSDT":
            continue
        f = funding(name, ho)
        if f is None or "funding_interval_hours" not in f:
            continue
        iv = f.funding_interval_hours
        cand = f.index[(iv < 8) & (iv.shift(1) == 8)]
        k = load(f"um_{perp}_1h.parquet", ho, ["close"])
        if k is None:
            continue
        c = np.log(k.close)
        first = c.first_valid_index()
        last_ev = None
        for t in cand:
            if not (lo <= t <= hi) or t < first + pd.Timedelta(days=60):
                continue
            prior = iv[(iv.index >= t - pd.Timedelta(days=30)) & (iv.index < t)]
            if len(prior) == 0 or (prior != 8).any():
                continue
            if last_ev is not None and t < last_ev + pd.Timedelta(days=90):
                continue
            last_ev = t
            f24 = f.funding_rate[(f.index > t - pd.Timedelta(hours=24)) & (f.index <= t)].sum()
            s = 1.0 if f24 > 0 else -1.0
            tb = t.floor("1h")
            ab = c - btc.reindex(c.index)
            g = lambda x: ab.get(x, np.nan)
            r72 = g(tb + 72 * H) - g(tb + H)          # bar index = open time; close of bar t+1h .. close of bar t+72h
            r24 = g(tb + 24 * H) - g(tb + H)
            fpaid = f.funding_rate[(f.index > tb + H) & (f.index <= tb + 73 * H)].sum()
            pe, px = k.close.get(tb + H, np.nan), k.close.get(tb + 72 * H, np.nan)
            rows.append(dict(perp=perp, t=t, s=s, f24=float(f24), crowd_loss=float(-s * r72), crowd_loss24=float(-s * r24),
                             contrarian_net=float(-s * ((px / pe - 1) if np.isfinite(pe) and np.isfinite(px) else np.nan)
                                                  + s * fpaid - 0.003)))
    D = pd.DataFrame(rows)
    D.to_csv(ROOT / f"research/experiments/E129_{partition}_events.csv", index=False)

    def st(col, X=None):
        X = D if X is None else X
        x = X.groupby(X.t.dt.floor("1D"))[col].mean().dropna()
        return dict(events=int(X[col].notna().sum()), days=len(x), mean_pct=round(float(X[col].mean() * 100), 2),
                    median_pct=round(float(X[col].median() * 100), 2), share_pos=round(float((X[col] > 0).mean()), 3),
                    t=round(float(nw_tstat(x.values, 5)), 2) if len(x) > 5 else None)
    res = {"partition": partition, "events": len(D)}
    if len(D):
        res.update(primary_crowd_loss_72h=st("crowd_loss"), h24=st("crowd_loss24"), long_crowded=st("crowd_loss", D[D.s > 0]),
                   short_crowded=st("crowd_loss", D[D.s < 0]), share_short_crowded=round(float((D.s < 0).mean()), 3),
                   contrarian_perp_net_72h=dict(n=int(D.contrarian_net.notna().sum()), mean_pct=round(float(D.contrarian_net.mean() * 100), 2),
                                                median_pct=round(float(D.contrarian_net.median() * 100), 2),
                                                worst_pct=round(float(D.contrarian_net.min() * 100), 1)))
    if len(D) < 20:
        res["verdict"] = "inconclusive (< 20 events): prospective, holdout not read"
    else:
        p = res["primary_crowd_loss_72h"]
        res["pass"] = bool(p["mean_pct"] > 0 and p["t"] is not None and p["t"] >= GATE[partition])
    print(json.dumps(res, indent=1, default=str))
    (ROOT / f"research/experiments/E129_{partition}_results.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "validation")
