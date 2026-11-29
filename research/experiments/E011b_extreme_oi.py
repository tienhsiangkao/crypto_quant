"""E011b — Liquidation-cascade check: continuation after down-moves by extreme OI-drop buckets, and
by taker imbalance residualized on the move. DISCOVERY only. Pooled BTC+ETH (std units).
Reproduce: python -m research.experiments.E011b_extreme_oi
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from research.experiments.E011_oi_conditioning import frame
from src.statistics.core import nw_se_mean

ROOT = Path(__file__).resolve().parents[2]
fs = []
for a in ["BTCUSDT", "ETHUSDT"]:
    f = frame(a)
    d = f.dropna(subset=["imb", "u"])
    b = np.polyfit(d.u, d.imb, 1)
    f["imb_res"] = f.imb - np.polyval(b, f.u)  # aggressive flow beyond what the move implies
    f["asset"] = a
    fs.append(f)
F = pd.concat(fs)
res = {}
for dirn, g in (("down", F[F.u < -1]), ("up", F[F.u > 1])):
    s = np.sign(g.u)
    for H in (1, 4):
        c = s * g[f"y{H}"]
        bk = pd.cut(g.doi_z, [-99, -2, -0.5, 0.5, 2, 99], labels=["<-2", "-2..-0.5", "-0.5..0.5", "0.5..2", ">2"])
        res[f"{dirn}_H{H}_by_doi"] = {str(k): [round(v.mean(), 3), round(nw_se_mean(v.values, H + 1), 3), len(v)] for k, v in c.groupby(bk, observed=True)}
        bi = pd.qcut(g.imb_res * s, 3, labels=["flow weaker than move", "typical", "flow stronger than move"])
        res[f"{dirn}_H{H}_by_imbres"] = {str(k): [round(v.mean(), 3), round(nw_se_mean(v.values, H + 1), 3), len(v)] for k, v in c.groupby(bi, observed=True)}
        hv = g.hv.astype(bool)
        res[f"{dirn}_H{H}_highvol_doi_lt_-2"] = [round(c[hv & (g.doi_z < -2)].mean(), 3), int((hv & (g.doi_z < -2)).sum())]
        res[f"{dirn}_H{H}_highvol_doi_ge_-2"] = [round(c[hv & (g.doi_z >= -2)].mean(), 3), int((hv & (g.doi_z >= -2)).sum())]
for k, v in res.items():
    print(k, v)
(ROOT / "research/experiments/E011b_results.json").write_text(json.dumps(res, indent=1))
