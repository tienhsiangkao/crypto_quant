"""E018 — Cross-sectional residual momentum: executable beta-neutral perp book.

Spec (fixed before looking at P&L, 2026-11-29):
  signal     composite S = mean rank of BTC-residual spot log returns over L in {3,7,14,30} days
             (E017), computed at 00:00 UTC from the point-in-time spot universe (top-50 by volume)
  tradable   members of that universe with a USD-M perp listed >= 30 days and priced at 01:00
  target     w_i ∝ rank_pct(S_i) - 0.5 among tradables, scaled to gross 1 (dollar-neutral);
             BTC perp hedge w_BTC = -sum_i w_i * beta_i (beta = trailing-60d BTC beta)
  holding    staggered 7-day: book_d = mean(target_d .. target_{d-6})
  execution  01:00 UTC perp price (1h after signal), taker. Costs per side: alts 8/15/30 bp
             (opt/base/pess), BTC 3/5.5/8 bp. Funding: actual settlements (long pays positive).
  P&L        daily 01:00 -> 01:00, simple returns on gross-1 book (capital = 1 notional/side ≈ 0.5)
Diagnostics: by year, long vs short leg, beta of P&L to BTC, within-day permutation null of S.
Partition: discovery (2020-03..2022-12) | validation (2023-24) | holdout (2025-01..2026-10).
Reproduce: python -m research.experiments.E018_xs_mom_strategy discovery
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from research.experiments.E017_xs_mom_robustness import composite
from src.data.store import DISCOVERY_END, HOLD, HOLDOUT_START, LOG, PROC
from src.data.xs_panel import build
from src.statistics.plotstyle import INK2, SERIES, plt

ROOT = Path(__file__).resolve().parents[2]
COSTS = {"opt": (8.0, 3.0), "base": (15.0, 5.5), "pess": (30.0, 8.0)}
STAGGER = 7


def perp_daily(include_holdout):
    px, fu, first = {}, {}, {}
    for p in sorted(PROC.glob("um_*_1h.parquet")):
        s = p.name.split("_")[1]
        k = pd.read_parquet(p)
        fpath = PROC / f"um_{s}_funding.parquet"
        f = pd.read_parquet(fpath).funding_rate if fpath.exists() else pd.Series(dtype=float)
        if include_holdout and (HOLD / p.name).exists():
            k = pd.concat([k, pd.read_parquet(HOLD / p.name)])
            if (HOLD / fpath.name).exists():
                f = pd.concat([f, pd.read_parquet(HOLD / fpath.name).funding_rate])
        c = k.close.copy()
        c.index = c.index + pd.Timedelta(hours=1)
        px[s] = c[c.index.hour == 1]            # 01:00 UTC execution price
        px[s].index = px[s].index.floor("1D")
        first[s] = k.index[0]
        if len(f):
            f.index = f.index.floor("h")
            fu[s] = f.groupby(f.index.ceil("1D")).sum()  # settlements in (d-1, d] incl. 00:00 d
    return pd.DataFrame(px), pd.DataFrame(fu), first


def run(partition="discovery", n_perm=100, gate=False):
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_1h_universe+um_1h+funding\tH007-S final holdout test (registry)\n")
    X = build(include_holdout=ho)
    E, U, beta = X["E"], X["U"], X["beta"]
    S = composite(E, U)
    PX, FU, first = perp_daily(ho)
    days = S.index
    PX = PX.reindex(days)
    FU = FU.reindex(days).fillna(0.0)
    age = pd.DataFrame({s: (days - first[s]).days for s in PX.columns}, index=days)
    cols = [c for c in S.columns if c in PX.columns]
    trad = (U[cols] & PX[cols].notna() & (age[cols] >= 30))
    ret_next = (PX.shift(-1) / PX - 1)                      # 01:00 d -> 01:00 d+1
    fund_next = FU.shift(-1)                                # settlements 08:00 d, 16:00 d, 00:00 d+1

    def target(sig):
        x = sig[cols].where(trad).rank(axis=1, pct=True).sub(0.5)
        x = x.sub(x.mean(axis=1), axis=0)
        w = x.div(x.abs().sum(axis=1), axis=0).fillna(0.0)
        hedge = -(w * beta[cols].reindex_like(w).fillna(1.0)).sum(axis=1)
        W = w.reindex(columns=PX.columns, fill_value=0.0)
        W["BTCUSDT"] = W["BTCUSDT"] + hedge
        if gate:  # H021: trade only on leverage-regime ON days (E034 regime, LEV >= 15%/yr)
            from research.experiments.E034_dormancy import regime
            on = (regime(include_holdout=ho) >= 0.15).astype(float).reindex(W.index).fillna(0.0)
            W = W.mul(on, axis=0)
        return W

    def book(sig):
        t = target(sig)
        return sum(t.shift(k).fillna(0.0) for k in range(STAGGER)) / STAGGER

    def pnl(W, c_alt, c_btc):
        r = ret_next.reindex(columns=W.columns).fillna(0.0)
        f = fund_next.reindex(columns=W.columns).fillna(0.0)
        price = (W * r).sum(axis=1)
        fund = -(W * f).sum(axis=1)
        dW = W.diff().abs().fillna(W.abs())
        cvec = pd.Series(c_alt, index=W.columns)
        cvec["BTCUSDT"] = c_btc
        cost = (dW * cvec).sum(axis=1) / 1e4
        return pd.DataFrame({"price": price, "funding": fund, "cost": cost, "turnover": dW.sum(axis=1),
                             "long_leg": (W.clip(lower=0) * r).sum(axis=1), "short_leg": (W.clip(upper=0) * r).sum(axis=1)})

    t0, t1 = {"discovery": (pd.Timestamp("2020-03-01", tz="UTC"), DISCOVERY_END),
              "validation": (DISCOVERY_END, HOLDOUT_START),
              "holdout": (HOLDOUT_START, pd.Timestamp("2026-10-30", tz="UTC"))}[partition]
    sl = slice(t0, t1 - pd.Timedelta(days=1))
    W = book(S)
    import os as _os
    if _os.environ.get("DUMP_BOOK"):  # optional: save daily target books for paper-signal equivalence checks
        W.to_parquet(ROOT / f"data/paper/research_book_{Path(__file__).stem}_{partition}.parquet")
    res = {"partition": partition, "avg_tradable": float(trad.loc[sl].sum(axis=1).mean())}
    for k, (ca, cb) in COSTS.items():
        d = pnl(W, ca, cb).loc[sl]
        net = d.price + d.funding - d.cost
        eq = (1 + net).cumprod()
        res[k] = dict(net_ann=float(net.mean() * 365), net_sr=float(net.mean() / net.std() * np.sqrt(365)),
                      gross_ann=float(d.price.mean() * 365), funding_ann=float(d.funding.mean() * 365),
                      cost_ann=float(d.cost.mean() * 365), turnover_ann=float(d.turnover.mean() * 365),
                      maxdd=float((eq / eq.cummax() - 1).min()), worst_day=float(net.min()))
        if k == "base":
            base, bnet = d, net
    btc = ret_next["BTCUSDT"].loc[sl].fillna(0.0)
    res["beta_to_btc"] = float(np.cov(bnet, btc)[0, 1] / btc.var())
    res["long_leg_ann"] = float(base.long_leg.mean() * 365)
    res["short_leg_ann"] = float(base.short_leg.mean() * 365)
    res["by_year_net_sr"] = {int(y): round(float(g.mean() / g.std() * np.sqrt(365)), 2) for y, g in bnet.groupby(bnet.index.year)}
    res["by_year_net_ret"] = {int(y): round(float(g.sum()), 3) for y, g in bnet.groupby(bnet.index.year)}
    rng = np.random.default_rng(18)
    null = []
    Sv = S[cols].values
    for _ in range(n_perm):
        sh = Sv.copy()
        for i in range(sh.shape[0]):
            m = np.isfinite(sh[i])
            sh[i, m] = rng.permutation(sh[i, m])
        dd = pnl(book(pd.DataFrame(sh, index=S.index, columns=cols)), *COSTS["base"]).loc[sl]
        nn = dd.price + dd.funding - dd.cost
        null.append(nn.mean() / nn.std() * np.sqrt(365))
    res["perm_null_sr_q"] = np.quantile(null, [0.05, 0.5, 0.95]).tolist()
    res["p_perm"] = float((1 + (np.array(null) >= res["base"]["net_sr"]).sum()) / (n_perm + 1))
    print(json.dumps(res, indent=1, default=float))
    fig, ax = plt.subplots(figsize=(8, 3.4))
    ax.plot((1 + bnet).cumprod(), color=SERIES[0], label="net (base)")
    ax.plot((1 + base.price).cumprod(), color=SERIES[1], lw=1, label="gross price")
    ax.axhline(1, color=INK2, lw=0.8)
    ax.set_yscale("log")
    ax.legend(fontsize=7)
    ax.set_title(f"E018 X-sectional residual momentum, beta-neutral perp book — {partition}")
    fig.savefig(ROOT / f"figures/E018{'_gated' if gate else ''}_xsmom_{partition}.png")
    (ROOT / f"research/experiments/E018{'_gated' if gate else ''}_{partition}_results.json").write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery", gate=len(sys.argv) > 2 and sys.argv[2] == "gated")
