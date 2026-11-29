"""E006 — Economic feasibility of H002 (multi-scale TSMOM) on USD-M perps.

Design fixed a priori (no parameter search on P&L):
  S_t       = H002 signal from spot hourly returns (src/signals/hourly.py)
  w*_t      = clip(S_t/2, -1, 1) * min(2, 0.40 / sigma_ann_t)        (40% vol at full signal)
  execution = taker at close t+1 (one-bar delay), no-trade band 0.25 (primary)
  costs     = 3 / 5.5 / 8 bp per side (optimistic/base/pessimistic), actual funding
Benchmarks: vol-targeted constant long with equal mean |w|; random-alignment null = the same
signal circularly shifted by a random offset >= 30 days (preserves turnover & autocorrelation).
Partition argument: discovery (2020-01..2022-12) | validation (2023-2024, logged as V4).
Reproduce: python -m research.experiments.E006_tsmom_economics discovery
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from src.backtesting.hourly_bt import run, summary
from src.data.store import DISCOVERY_END, HOLDOUT_START, load, load_funding, load_through_holdout
from src.signals.hourly import H002_LS, hourly_returns, sigma, window_sum
from src.statistics.plotstyle import ASSET_COLOR, INK2, plt

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ["BTCUSDT", "ETHUSDT"]
COSTS = {"opt": 3.0, "base": 5.5, "pess": 8.0}
BAND = 0.25


REASON = "H002-S1 final holdout test (registry)"


def signal_frame(a, partition="discovery"):
    df = load_through_holdout("spot", a, "1m", REASON) if partition == "holdout" else load("spot", a, "1m")
    r = hourly_returns(df[df.index >= "2017-10-01"])
    sig = sigma(r.values)
    S = np.mean([window_sum(r.values, L) / (sig * np.sqrt(L)) for L in H002_LS], axis=0)
    sig_ann = sig * np.sqrt(8760)
    w = np.clip(S / 2, -1, 1) * np.minimum(2, 0.40 / sig_ann)
    return pd.DataFrame({"S": S, "sig_ann": sig_ann, "w": w}, index=r.index)


def window(partition):
    return {"discovery": (pd.Timestamp("2020-01-01", tz="UTC"), DISCOVERY_END),
            "validation": (DISCOVERY_END, HOLDOUT_START),
            "holdout": (HOLDOUT_START, pd.Timestamp("2026-11-01", tz="UTC"))}[partition]


def main(partition="discovery"):
    t0, t1 = window(partition)
    res = {"partition": partition, "start": str(t0), "end": str(t1), "assets": {}}
    rng = np.random.default_rng(11)
    fig, axs = plt.subplots(1, 3, figsize=(13, 3.6))
    port = {}
    for a in ASSETS:
        sf = signal_frame(a, partition)
        ho = partition == "holdout"
        px = (load_through_holdout("um", a, "1h", REASON) if ho else load("um", a, "1h")).close
        fu = load_funding(a, REASON if ho else None)
        sl = slice(t0, t1 - pd.Timedelta(hours=1))
        px = px.loc[sl]
        fu = fu.loc[sl]
        tgt = sf.w.reindex(px.index)
        out = {}
        for ck, c in COSTS.items():
            for band in (0.0, 0.1, BAND, 0.5):
                bt = run(px, tgt, c, fu, band=band)
                out[f"{ck}_band{band}"] = summary(bt)
        prim = run(px, tgt, COSTS["base"], fu, band=BAND)
        port[a] = prim
        # vol-targeted long benchmark with matched mean |w|
        wl = np.minimum(2, 0.40 / sf.sig_ann.reindex(px.index))
        wl = wl * (prim.w.abs().mean() / wl.mean())
        bl = run(px, wl, COSTS["base"], fu, band=BAND)
        out["bench_long_voltarget"] = summary(bl)
        # random-alignment null (circular shift of the signal by >= 30 days)
        n = len(tgt)
        null_sh = []
        for _ in range(200):
            k = rng.integers(24 * 30, n - 24 * 30)
            sh = pd.Series(np.roll(tgt.values, k), tgt.index)
            null_sh.append(summary(run(px, sh, COSTS["base"], fu, band=BAND))["net_sharpe"])
        null_sh = np.array(null_sh)
        out["null_shift_sharpe_q"] = np.quantile(null_sh, [0.05, 0.5, 0.95]).tolist()
        out["p_vs_shift_null"] = float((1 + (null_sh >= out[f"base_band{BAND}"]["net_sharpe"]).sum()) / 201)
        # decomposition: beta to the underlying and long/short split
        X = prim.ret.values
        y = prim.net.values
        beta = np.cov(y, X)[0, 1] / X.var()
        alpha = (y - beta * X).mean() * 8760
        w_held = prim.w.shift(1).fillna(0)
        out["decomp"] = dict(beta=float(beta), alpha_ann=float(alpha),
                             gross_from_longs_ann=float(prim.gross[w_held > 0].sum() / (n / 8760)),
                             gross_from_shorts_ann=float(prim.gross[w_held < 0].sum() / (n / 8760)),
                             underlying_ann_ret=float(X.mean() * 8760))
        # by calendar year (primary config)
        out["by_year_net_sharpe"] = {int(y): float(g.net.mean() / g.net.std() * np.sqrt(8760)) for y, g in prim.groupby(prim.index.year)}
        res["assets"][a] = out
        p = out[f"base_band{BAND}"]
        print(a, f"gross SR {p['gross_sharpe']:.2f} net SR {p['net_sharpe']:.2f} ann {p['net_ann_ret']:.1%} turnover {p['ann_turnover']:.0f}x cost {p['ann_cost']:.1%} fund {p['ann_funding']:.1%} | long-bench SR {out['bench_long_voltarget']['net_sharpe']:.2f} | shift-null q {np.round(out['null_shift_sharpe_q'], 2)} p {out['p_vs_shift_null']:.3f} | beta {beta:.2f} alpha {alpha:.1%}", flush=True)
        eq = (1 + prim.net).cumprod()
        axs[0].plot(eq.index, eq, color=ASSET_COLOR[a], label=f"{a} TSMOM net")
        axs[0].plot(eq.index, (1 + prim.gross).cumprod(), color=ASSET_COLOR[a], lw=0.8, ls=":")
        axs[0].plot(eq.index, (1 + bl.net).cumprod(), color=ASSET_COLOR[a], lw=0.8, ls="--")
        axs[1].plot(eq.index, eq / eq.cummax() - 1, color=ASSET_COLOR[a])
        axs[2].hist(null_sh, bins=30, color=ASSET_COLOR[a], alpha=0.5, label=f"{a} shifted-signal null")
        axs[2].axvline(p["net_sharpe"], color=ASSET_COLOR[a], lw=2)
    pr = (port["BTCUSDT"].net + port["ETHUSDT"].net) / 2
    res["portfolio_50_50"] = dict(net_sharpe=float(pr.mean() / pr.std() * np.sqrt(8760)), net_ann=float(pr.mean() * 8760))
    print("portfolio", res["portfolio_50_50"])
    axs[0].set_title(f"equity ({partition}): net solid, gross dotted, vol-tgt long dashed")
    axs[0].set_yscale("log")
    axs[0].legend(fontsize=7)
    axs[1].set_title("drawdown, TSMOM net")
    axs[2].set_title("net Sharpe: strategy (line) vs shifted-signal null")
    axs[2].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(ROOT / f"figures/E006_tsmom_{partition}.png")
    (ROOT / f"research/experiments/E006_{partition}_results.json").write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "discovery")
