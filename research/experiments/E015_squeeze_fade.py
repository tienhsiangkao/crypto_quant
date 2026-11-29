"""E015 — Short-squeeze fade (H006): executable economics.

Event at hour t (perp bar [t, t+1h)): u_t > 1 (up-move > 1 sigma), high-vol regime,
dOI_z_t < -2 (sharp open-interest drop during the move = shorts covering / being liquidated).
Trade: short the perp at the close of bar t+1 (ONE FULL BAR after the event bar closes — the OI
snapshot and bar are final by then), cover at the close of bar t+1+K, K in {3} (primary), {1,6,12}
(sensitivity). Overlapping events in the same symbol within an open trade are skipped.
P&L per trade in bp = -(log P_{exit} - log P_{entry}) * 1e4 - cost (round trip) - funding paid.
Costs per side: BTC/ETH 5.5 bp, alts 15 bp (base); alts 30 bp (pess.).
Partition: discovery (cached panel) | validation | holdout.
Reproduce: python -m research.experiments.E015_squeeze_fade discovery
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from src.data.store import DISCOVERY_END, HOLD, HOLDOUT_START, LOG, PROC, load
from src.signals.oi import hourly_oi_frame

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / "data" / "processed" / "cache"
SYMS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "DOGEUSDT", "ADAUSDT", "BNBUSDT", "LINKUSDT",
        "AVAXUSDT", "DOTUSDT", "LTCUSDT", "BCHUSDT", "ETCUSDT", "MATICUSDT", "ATOMUSDT", "FILUSDT",
        "NEARUSDT", "TRXUSDT", "UNIUSDT", "AAVEUSDT", "SANDUSDT", "AXSUSDT"]
WIN = {"discovery": (None, DISCOVERY_END), "validation": (DISCOVERY_END, HOLDOUT_START),
       "holdout": (HOLDOUT_START, pd.Timestamp("2026-11-01", tz="UTC"))}


def panel(partition):
    CACHE.mkdir(parents=True, exist_ok=True)
    cp = CACHE / f"oi_panel_{partition}.parquet"
    if cp.exists() and partition != "holdout":
        return pd.read_parquet(cp)
    lo, hi = WIN[partition]
    fs = []
    for s in SYMS:
        mp = PROC / f"um_{s}_metrics.parquet"
        if not mp.exists():
            continue
        m = pd.read_parquet(mp)
        perp = load("um", s, "1h")
        fp = pd.read_parquet(PROC / f"um_{s}_funding.parquet").funding_rate
        if partition == "holdout":
            m = pd.concat([m, pd.read_parquet(HOLD / f"um_{s}_metrics.parquet")])
            perp = pd.concat([perp, pd.read_parquet(HOLD / f"um_{s}_1h.parquet")])
            fp = pd.concat([fp, pd.read_parquet(HOLD / f"um_{s}_funding.parquet").funding_rate])
        start = (lo - pd.Timedelta(days=120)) if lo is not None else perp.index[0]
        perp = perp[(perp.index >= start) & (perp.index < hi)]
        if len(perp) < 24 * 60:
            continue
        f = hourly_oi_frame(perp, perp, m)
        f["close"] = perp.close.reindex(f.index)
        fp.index = fp.index.floor("h")
        f["funding_at"] = fp.groupby(level=0).sum().reindex(f.index).fillna(0.0)
        first_ok = m.index[0] + pd.Timedelta(days=30)
        f = f[(f.index >= max(first_ok, lo) if lo is not None else f.index >= first_ok)]
        f["sym"] = s
        fs.append(f)
    P = pd.concat(fs)
    if partition != "holdout":
        P.to_parquet(cp)
    return P


def trades(P, K, cost_alt, cost_major=5.5):
    out = []
    for s, f in P.groupby("sym"):
        f = f.sort_index()
        ev = np.where((f.u > 1) & f.hv.astype(bool) & (f.doi_z < -2))[0]
        lp = np.log(f.close.values)
        fund = f.funding_at.values
        busy_until = -1
        c = cost_major if s in ("BTCUSDT", "ETHUSDT") else cost_alt
        for i in ev:
            e, x = i + 1, i + 1 + K  # entry at close of bar t+1, exit at close of bar t+1+K
            if e <= busy_until or x >= len(f) or not (np.isfinite(lp[e]) and np.isfinite(lp[x])):
                continue
            # contiguous hourly bars required
            if (f.index[x] - f.index[i]) != pd.Timedelta(hours=x - i):
                continue
            gross = -(lp[x] - lp[e]) * 1e4
            # held over (close of bar e, close of bar x] = (idx[e]+1h, idx[x]+1h]; a settlement at time
            # tau is stored on the bar opening at tau -> bars e+2 .. x+1. Short receives positive funding.
            fpaid = fund[e + 2: x + 2].sum() * 1e4
            out.append(dict(sym=s, t=f.index[i], gross_bp=gross, funding_bp=fpaid, cost_bp=2 * c,
                            net_bp=gross + fpaid - 2 * c, sig_bp=f.sig.values[i] * 1e4))
            busy_until = x
    return pd.DataFrame(out)


def summarize(T, n_boot=2000, seed=1):
    if len(T) == 0:
        return {"n": 0}
    days = T.t.dt.floor("1D")
    g = T.groupby(days).net_bp.sum()
    cnt = T.groupby(days).size()
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(g), size=(n_boot, len(g)))
    boot = g.values[idx].sum(axis=1) / cnt.values[idx].sum(axis=1)
    gg = T.groupby(days).gross_bp.sum()
    bootg = gg.values[idx].sum(axis=1) / cnt.values[idx].sum(axis=1)
    return dict(n=len(T), n_days=int(len(g)), n_symbols=int(T.sym.nunique()),
                mean_gross_bp=float(T.gross_bp.mean()), mean_net_bp=float(T.net_bp.mean()),
                median_net_bp=float(T.net_bp.median()), hit_rate=float((T.net_bp > 0).mean()),
                ci95_net_bp=np.quantile(boot, [0.025, 0.975]).tolist(), p_net_le_0=float((boot <= 0).mean()),
                ci95_gross_bp=np.quantile(bootg, [0.025, 0.975]).tolist(), p_gross_le_0=float((bootg <= 0).mean()),
                worst_trade_bp=float(T.net_bp.min()), share_top10_days=float(g.sort_values(ascending=False).head(10).sum() / g.sum()) if g.sum() > 0 else None,
                by_year={int(y): [round(v.net_bp.mean(), 1), len(v)] for y, v in T.groupby(T.t.dt.year)},
                alts_only_mean_net=float(T[~T.sym.isin(["BTCUSDT", "ETHUSDT"])].net_bp.mean()))


def run(partition="discovery"):
    if partition == "holdout":
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tum_22sym_1h_metrics_funding\tH006-S final holdout test (registry)\n")
    P = panel(partition)
    res = {"partition": partition}
    for K in (3, 1, 6, 12):
        for name, ca in (("base", 15.0), ("pess", 30.0)):
            T = trades(P, K, ca)
            res[f"K{K}_{name}"] = summarize(T)
            if K == 3 and name == "base":
                T.to_csv(ROOT / f"research/experiments/E015_{partition}_trades_K3.csv", index=False)
    print(json.dumps({k: {kk: (round(vv, 2) if isinstance(vv, float) else vv) for kk, vv in v.items()} if isinstance(v, dict) else v for k, v in res.items()}, indent=1, default=float))
    (ROOT / f"research/experiments/E015_{partition}_results.json").write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
