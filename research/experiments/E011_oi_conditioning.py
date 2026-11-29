"""E011 — Does the open-interest change during a move determine whether it continues or reverts?
DISCOVERY only (BTC 2020-09..2022-12, ETH 2021-12..2022-12). Exploratory.

Continuation measure: c_H = sign(u_t) * y_H(t)  (positive = continuation, std units).
(a) mean c_H for |u_t| > 1 by OI-change tercile (doi_z), all hours and high-vol hours, by direction.
(b) HAC regression: y_H = a + b1 u + b2 u*doi_z + b3 u*hv + b4 doi_z.
(c) Permutation null for b2: shuffle doi_z in 24h blocks (keeps returns intact).
(d) Robustness: target skipping one bar; perp target; taker-imbalance instead of OI.
Reproduce: python -m research.experiments.E011_oi_conditioning
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

from src.data.store import DISCOVERY_END, PROC, load
from src.signals.oi import hourly_oi_frame
from src.statistics.core import nw_se_mean
from src.statistics.plotstyle import ASSET_COLOR, INK2, plt

ROOT = Path(__file__).resolve().parents[2]


def frame(a):
    spot = load("spot", a, "1m")
    spot = spot[(spot.index >= "2020-05-01") & (spot.index < DISCOVERY_END)]
    perp = load("um", a, "1h")
    m = pd.read_parquet(PROC / f"um_{a}_metrics.parquet")
    f = hourly_oi_frame(spot, perp, m)
    return f[(f.index >= m.index[0] + pd.Timedelta(days=30)) & (f.index < DISCOVERY_END - pd.Timedelta(hours=8))]


def interaction(f, H, cond="doi_z", target=None):
    target = target or f"y{H}"
    d = f[["u", cond, "hv", target]].dropna()
    X = pd.DataFrame({"u": d.u, "u_x_c": d.u * d[cond], "u_x_hv": d.u * d.hv, "c": d[cond]})
    ols = sm.OLS(d[target], sm.add_constant(X)).fit(cov_type="HAC", cov_kwds={"maxlags": 2 * H + 4})
    return ols.params, ols.tvalues, d, X


def perm_null(d, H, n=300, seed=3):
    rng = np.random.default_rng(seed)
    c = d["doi_z"].values
    nb = len(c) // 24
    blocks = c[: nb * 24].reshape(nb, 24)
    out = []
    for _ in range(n):
        cs = np.concatenate([blocks[rng.permutation(nb)].ravel(), c[nb * 24:]])
        X = np.column_stack([np.ones(len(c)), d.u, d.u * cs, d.u * d.hv, cs])
        b = np.linalg.lstsq(X, d[f"y{H}"].values, rcond=None)[0]
        out.append(b[2])
    return np.array(out)


def main():
    res = {}
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.6))
    for a in ["BTCUSDT", "ETHUSDT"]:
        f = frame(a)
        o = {"start": str(f.index[0]), "end": str(f.index[-1]), "n": len(f),
             "corr_u_doi": float(f.u.corr(f.doi_z)), "corr_u_imb": float(f.u.corr(f.imb))}
        big = f[f.u.abs() > 1].copy()
        big["terc"] = pd.qcut(big.doi_z, 3, labels=["OI falls", "OI flat", "OI rises"])
        tab = {}
        for H in (1, 4):
            big[f"c{H}"] = np.sign(big.u) * big[f"y{H}"]
            for scope, g in (("all", big), ("highvol", big[big.hv])):
                for dirn, gg in (("up", g[g.u > 0]), ("down", g[g.u < 0])):
                    s = gg.groupby("terc", observed=True)[f"c{H}"]
                    tab[f"H{H}_{scope}_{dirn}"] = {k: [round(v.mean(), 4), round(nw_se_mean(v.values, H + 1), 4), len(v)] for k, v in s}
        o["continuation_by_oi_tercile"] = tab
        for H in (1, 4):
            p, t, d, X = interaction(f, H)
            null = perm_null(d, H)
            o[f"reg_H{H}"] = {"coef": p.round(4).to_dict(), "t": t.round(2).to_dict(),
                              "perm_p_b2_pos": float((1 + (null >= p["u_x_c"]).sum()) / (len(null) + 1)),
                              "perm_null_sd": float(null.std())}
            p2, t2, *_ = interaction(f, H, target=f"y{H}_skip1")
            o[f"reg_H{H}_skip1"] = {"b2": round(p2["u_x_c"], 4), "t": round(t2["u_x_c"], 2)}
            p3, t3, *_ = interaction(f, H, target=f"yp{H}")
            o[f"reg_H{H}_perp"] = {"b2": round(p3["u_x_c"], 4), "t": round(t3["u_x_c"], 2)}
            p4, t4, *_ = interaction(f, H, cond="imb")
            o[f"reg_H{H}_imb"] = {"b2": round(p4["u_x_c"], 4), "t": round(t4["u_x_c"], 2)}
        res[a] = o
        print(a, json.dumps({k: v for k, v in o.items() if k != "continuation_by_oi_tercile"}), flush=True)
        for k in ("H1_all_up", "H1_all_down", "H1_highvol_down"):
            print("  ", k, tab[k])
        for j, H in enumerate((1, 4)):
            for dirn, ls in (("up", "-"), ("down", "--")):
                v = tab[f"H{H}_all_{dirn}"]
                xs = np.arange(3) + 0.08 * (a == "ETHUSDT")
                axs[j].errorbar(xs, [v[k][0] for k in v], yerr=[1.96 * v[k][1] for k in v], fmt="o" + ls, ms=4,
                                color=ASSET_COLOR[a], lw=1, label=f"{a} after {dirn}-move")
    for j, H in enumerate((1, 4)):
        axs[j].axhline(0, color=INK2, lw=0.8)
        axs[j].set_xticks(range(3))
        axs[j].set_xticklabels(["OI falls", "OI flat", "OI rises"])
        axs[j].set_title(f"continuation over next {H}h after |u|>1 move (std units, 95% CI)")
    axs[0].legend(fontsize=6)
    fig.tight_layout()
    fig.savefig(ROOT / "figures/E011_oi_conditioning.png")
    (ROOT / "research/experiments/E011_results.json").write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
