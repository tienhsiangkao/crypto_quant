"""E021 — H009-S: executable long-tail winner-fade book on USD-M perps.

Spec (fixed 2026-11-29 BEFORE the tail perp data was downloaded or any P&L seen):
  universe  point-in-time spot volume ranks 51-200 (age >= 60d, full 588-symbol universe)
  signal    H007 composite S on BTC-residual spot returns (E017/E020), ranked within that universe
  short     coins in the top decile of S that have a tradable perp (perp listed >= 30 days, priced at
            01:00 UTC); equal weight, gross short notional = 1
  integrity (amendment v2, 2026-11-29, before any output) shortable only if |log(perp/(scale*spot))| < 10%
            at d (scale 1e3/1e6 for 1000x contracts) — excludes delisting dislocations / token mismatches
  hedge     long BTC perp, notional = sum_i |w_i| * beta_i (beta: trailing-60d BTC beta, floored at 0)
  holding   staggered 7 days: book_d = mean(target_d .. target_{d-6})
  execution 01:00 UTC perp close (1h after signal), taker; costs per side: tail 15/30/60 bp
            (opt/base/pess), BTC 3/5.5/8 bp; actual funding (short receives positive, pays negative)
Reported: net/gross, funding leg, costs, Sharpe, maxDD, worst day, median week, top-10-day share,
by year, capacity proxy (median 30d spot quote volume of shorted names), permutation null (shuffle S
within day among tradables).
Partition: discovery (2020-06..2022-12) | validation (2023-24) | holdout (2025-01..2026-10).
Reproduce: python -m research.experiments.E021_tail_fade_strategy discovery
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from research.experiments.E017_xs_mom_robustness import composite
from src.data.store import DISCOVERY_END, HOLD, HOLDOUT_START, LOG, PROC
from src.data.xs_panel import build

ROOT = Path(__file__).resolve().parents[2]
COSTS = {"opt": (15.0, 3.0), "base": (30.0, 5.5), "pess": (60.0, 8.0)}
STAGGER = 7
MAP = json.loads((ROOT / "data/manifests/spot_perp_map_2026-11-29.json").read_text())["spot_to_perp"]


def perp_daily(perp_syms, include_holdout):
    px, fu, first = {}, {}, {}
    for s in perp_syms:
        p = PROC / f"um_{s}_1h.parquet"
        if not p.exists():
            continue
        k = pd.read_parquet(p)
        fp = PROC / f"um_{s}_funding.parquet"
        f = pd.read_parquet(fp).funding_rate if fp.exists() else pd.Series(dtype=float)
        if include_holdout and (HOLD / p.name).exists():
            k = pd.concat([k, pd.read_parquet(HOLD / p.name)])
            if (HOLD / fp.name).exists():
                f = pd.concat([f, pd.read_parquet(HOLD / fp.name).funding_rate])
        c = k.close.copy()
        c.index = c.index + pd.Timedelta(hours=1)
        c = c[c.index.hour == 1]
        c.index = c.index.floor("1D")
        px[s], first[s] = c, k.index[0]
        if len(f):
            f.index = f.index.floor("h")
            fu[s] = f.groupby(f.index.ceil("1D")).sum()
    return pd.DataFrame(px), pd.DataFrame(fu), first


def run(partition="discovery", n_perm=100):
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_1h_all+um_1h_tail+funding\tH009-S final holdout test (registry)\n")
    X = build(top_n=200, rank_min=51, symbols="all", include_holdout=ho)
    E, U, beta, qv30 = X["E"], X["U"], X["beta"], X["qv30"]
    S = composite(E, U)
    days = S.index
    spot_cols = [c for c in S.columns if c in MAP]
    PX, FU, first = perp_daily(sorted({MAP[c] for c in spot_cols} | {"BTCUSDT"}), ho)
    PX, FU = PX.reindex(days), FU.reindex(days).fillna(0.0)
    # express perp data in spot-symbol columns
    P = pd.DataFrame({c: PX[MAP[c]] for c in spot_cols if MAP[c] in PX}, index=days)
    F = pd.DataFrame({c: FU[MAP[c]] if MAP[c] in FU else 0.0 for c in P.columns}, index=days)
    age = pd.DataFrame({c: (days - first[MAP[c]]).days for c in P.columns}, index=days)
    cols = list(P.columns)
    # integrity (amendment v2, before any output): perp must track its spot coin on day d
    spot_px = X["P"][cols]
    scale = pd.Series({c: (1e6 if MAP[c].startswith("1000000") else 1e3 if MAP[c].startswith("1000") and not c.startswith("1000") else 1.0) for c in cols})
    basis_ok = (np.log(P / spot_px.mul(scale, axis=1)).abs() < 0.10)
    trad = U[cols] & P.notna() & (age >= 30) & basis_ok
    btc = PX["BTCUSDT"]
    ret = (P.shift(-1) / P - 1)
    btc_ret = (btc.shift(-1) / btc - 1)
    fund_next = F.shift(-1)
    btc_fund_next = FU["BTCUSDT"].shift(-1) if "BTCUSDT" in FU else pd.Series(0.0, index=days)
    b = beta[cols].clip(lower=0).fillna(1.0)

    def target(sig):
        s = sig[cols].where(trad)
        r = s.rank(axis=1, pct=True)
        short = (r > 0.9) & s.notna()
        n = short.sum(axis=1).replace(0, np.nan)
        w = -short.astype(float).div(n, axis=0).fillna(0.0)
        hedge = -(w * b).sum(axis=1)  # positive BTC notional
        return w, hedge

    def book(sig):
        w, h = target(sig)
        W = sum(w.shift(k).fillna(0.0) for k in range(STAGGER)) / STAGGER
        Hh = sum(h.shift(k).fillna(0.0) for k in range(STAGGER)) / STAGGER
        return W, Hh

    def pnl(W, Hh, ca, cb):
        r = ret.fillna(0.0)
        price = (W * r).sum(axis=1) + Hh * btc_ret.fillna(0.0)
        fund = -(W * fund_next.fillna(0.0)).sum(axis=1) - Hh * btc_fund_next.fillna(0.0)
        cost = (W.diff().abs().fillna(W.abs()).sum(axis=1) * ca + Hh.diff().abs().fillna(Hh.abs()) * cb) / 1e4
        return pd.DataFrame({"price": price, "funding": fund, "cost": cost,
                             "short_leg": (W * r).sum(axis=1), "hedge_leg": Hh * btc_ret.fillna(0.0)})

    t0, t1 = {"discovery": (pd.Timestamp("2020-06-01", tz="UTC"), DISCOVERY_END),
              "validation": (DISCOVERY_END, HOLDOUT_START),
              "holdout": (HOLDOUT_START, pd.Timestamp("2026-10-30", tz="UTC"))}[partition]
    sl = slice(t0, t1 - pd.Timedelta(days=1))
    W, Hh = book(S)
    res = {"partition": partition, "avg_shorts": float((target(S)[0] < 0).sum(axis=1).loc[sl].mean()),
           "avg_tradable": float(trad.sum(axis=1).loc[sl].mean())}
    for k, (ca, cb) in COSTS.items():
        d = pnl(W, Hh, ca, cb).loc[sl]
        net = d.price + d.funding - d.cost
        eq = (1 + net).cumprod()
        wk = net.resample("W").sum()
        top = net.sort_values(ascending=False)
        res[k] = dict(net_ann=float(net.mean() * 365), sharpe=float(net.mean() / net.std() * np.sqrt(365)),
                      gross_ann=float(d.price.mean() * 365), funding_ann=float(d.funding.mean() * 365),
                      cost_ann=float(d.cost.mean() * 365), maxdd=float((eq / eq.cummax() - 1).min()),
                      worst_day=float(net.min()), best_day=float(net.max()), median_week=float(wk.median()),
                      pct_weeks_pos=float((wk > 0).mean()),
                      top10_day_share=float(top.head(10).sum() / net.sum()) if net.sum() > 0 else None)
        if k == "base":
            base, bnet = d, net
    res["short_leg_ann"] = float(base.short_leg.mean() * 365)
    res["hedge_leg_ann"] = float(base.hedge_leg.mean() * 365)
    res["by_year_base"] = {int(y): dict(ret=round(float(g.sum()), 3), sr=round(float(g.mean() / g.std() * np.sqrt(365)), 2))
                           for y, g in bnet.groupby(bnet.index.year)}
    w0, _ = target(S)
    shorted_qv = qv30[cols].where(w0 < 0).loc[sl]
    res["capacity_median_qv30_usd_of_shorted"] = float(np.nanmedian(shorted_qv.values))
    rng = np.random.default_rng(21)
    Sv = S[cols].where(trad).values
    null = []
    for _ in range(n_perm):
        sh = Sv.copy()
        for i in range(sh.shape[0]):
            m = np.isfinite(sh[i])
            sh[i, m] = rng.permutation(sh[i, m])
        Wn, Hn = book(pd.DataFrame(sh, index=days, columns=cols))
        dd = pnl(Wn, Hn, *COSTS["base"]).loc[sl]
        nn = dd.price + dd.funding - dd.cost
        null.append(nn.mean() / nn.std() * np.sqrt(365))
    res["perm_null_sr_q"] = np.quantile(null, [0.05, 0.5, 0.95]).tolist()
    res["p_perm"] = float((1 + (np.array(null) >= res["base"]["sharpe"]).sum()) / (n_perm + 1))
    print(json.dumps(res, indent=1, default=float))
    (ROOT / f"research/experiments/E021_{partition}_results.json").write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
