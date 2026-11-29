"""E012 — Cross-sectional replication of the OI-conditioning tests on 20 alt perps (+BTC, ETH).

Predictions written BEFORE running on the alt data (2026-11-29):
  T1 liquidation leg (H005): in high-vol hours, continuation after down-moves (u < -1) is MORE
     NEGATIVE when dOI_z < -2 than when dOI_z >= -2.  Expectation after E011b: no difference.
  T2 squeeze leg (exploratory from E011b; the confirmatory read is the ALTS_ONLY variant): in high-vol hours, continuation over 4h after up-moves
     (u > 1) is more negative when dOI_z < -2 than when dOI_z >= -2.
  T3 H003 in the alt panel (descriptive): pooled u x highvol interaction is negative.
Returns are perp hourly returns (alts have no 1m spot history here). DISCOVERY only: data
< 2023-01-01. Alts have OI from their first metrics file (~2020-09 or later).
Inference: day-clustered bootstrap (resample calendar days across the pooled panel), 1000 draws,
because events cluster in market-wide crashes across coins.
Reproduce: python -m research.experiments.E012_oi_alts_panel
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.data.store import DISCOVERY_END, PROC, build_metrics, load
from src.signals.oi import hourly_oi_frame

ROOT = Path(__file__).resolve().parents[2]
SYMS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "DOGEUSDT", "ADAUSDT", "BNBUSDT", "LINKUSDT",
        "AVAXUSDT", "DOTUSDT", "LTCUSDT", "BCHUSDT", "ETCUSDT", "MATICUSDT", "ATOMUSDT", "FILUSDT",
        "NEARUSDT", "TRXUSDT", "UNIUSDT", "AAVEUSDT", "SANDUSDT", "AXSUSDT"]


def panel():
    fs = []
    for s in SYMS:
        mp = PROC / f"um_{s}_metrics.parquet"
        if not mp.exists():
            if build_metrics(s).get("rows", 0) == 0:
                continue
        m = pd.read_parquet(mp)
        perp = load("um", s, "1h")
        perp = perp[perp.index < DISCOVERY_END]
        if m.index[0] >= DISCOVERY_END - pd.Timedelta(days=120):
            continue
        f = hourly_oi_frame(perp, perp, m)  # perp 1h used as the price series
        f = f[(f.index >= m.index[0] + pd.Timedelta(days=30)) & (f.index < DISCOVERY_END - pd.Timedelta(hours=8))]
        f["sym"] = s
        fs.append(f.dropna(subset=["u", "doi_z", "y1", "y4"]))
    return pd.concat(fs)


def diff_stat(F, dirn, H):
    g = F[(F.hv) & ((F.u < -1) if dirn == "down" else (F.u > 1))]
    c = np.sign(g.u) * g[f"y{H}"]
    ext = g.doi_z < -2
    return c[ext].mean() - c[~ext].mean(), c[ext].mean(), c[~ext].mean(), int(ext.sum()), int((~ext).sum())


def h003_coef(F):
    X = np.column_stack([np.ones(len(F)), F.u, F.u * F.hv])
    return np.linalg.lstsq(X, F.y1.values, rcond=None)[0][2]


def main():
    F = panel()
    F = F.copy()
    F["day"] = F.index.floor("1D")
    res = {"symbols": sorted(F.sym.unique().tolist()), "n_obs": len(F)}
    days = F.day.unique()
    groups = {d: g for d, g in F.groupby("day")}
    rng = np.random.default_rng(12)
    tests = {"T1_down_H1": ("down", 1), "T1_down_H4": ("down", 4), "T2_up_H1": ("up", 1), "T2_up_H4": ("up", 4)}
    alts = ~F.sym.isin(["BTCUSDT", "ETHUSDT"])
    galts = {d: g[~g.sym.isin(["BTCUSDT", "ETHUSDT"])] for d, g in groups.items()}
    boots_alt = {k: [] for k in tests}
    boots = {k: [] for k in tests}
    boots["T3"] = []
    for _ in range(1000):
        B = pd.concat([groups[d] for d in rng.choice(days, len(days))])
        for k, (dirn, H) in tests.items():
            boots[k].append(diff_stat(B, dirn, H)[0])
        boots["T3"].append(h003_coef(B))
        BA = pd.concat([galts[d] for d in rng.choice(days, len(days))])
        for k, (dirn, H) in tests.items():
            boots_alt[k].append(diff_stat(BA, dirn, H)[0])
    for k, (dirn, H) in tests.items():
        d, e, ne, n_e, n_ne = diff_stat(F, dirn, H)
        b = np.array(boots[k])
        res[k] = dict(diff=round(d, 4), cont_extreme=round(e, 4), cont_other=round(ne, 4), n_extreme=n_e, n_other=n_ne,
                      ci95=np.quantile(b, [0.025, 0.975]).round(4).tolist(), p_diff_lt_0=float((b >= 0).mean()))
        d, e, ne, n_e, n_ne = diff_stat(F[alts], dirn, H)
        b = np.array(boots_alt[k])
        res[k + "_ALTS_ONLY"] = dict(diff=round(d, 4), cont_extreme=round(e, 4), cont_other=round(ne, 4), n_extreme=n_e,
                                    n_other=n_ne, ci95=np.quantile(b, [0.025, 0.975]).round(4).tolist(),
                                    p_diff_lt_0=float((b >= 0).mean()))
    t3 = h003_coef(F)
    res["T3_u_x_hv"] = dict(coef=round(t3, 4), ci95=np.quantile(boots["T3"], [0.025, 0.975]).round(4).tolist())
    # per-symbol T2 H4 (descriptive)
    res["T2_H4_by_symbol"] = {s: [round(x, 3) if isinstance(x, float) else x for x in diff_stat(g, "up", 4)] for s, g in F.groupby("sym")}
    print(json.dumps(res, indent=1, default=float))
    (ROOT / "research/experiments/E012_results.json").write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
