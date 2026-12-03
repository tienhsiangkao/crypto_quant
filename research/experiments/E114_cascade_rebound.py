"""E114 — H101: market-wide crash hours (equal-weight top-100 basket ≤ −4%) rebound over the next 72 hours (spec: REGISTRY H101).

Holdout not used (contaminated by H079b). Reproduce: python -m research.experiments.E114_cascade_rebound discovery|validation
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from research.experiments.E095_pump_reversal import H, load
from src.data.xs_panel import build

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2018-01-01", "2022-12-28"), "validation": ("2023-01-01", "2024-12-28")}
MIN_EV = {"discovery": 8, "validation": 4}


def basket(lo, hi):
    X = build(top_n=100, rank_min=1, symbols="all")
    U = X["U"]
    U = U.loc[(U.index >= lo.floor("1D") - pd.Timedelta(days=1)) & (U.index <= hi + pd.Timedelta(days=5))]
    syms = [s for s in U.columns if U[s].any()]
    idx = pd.date_range(lo, hi + pd.Timedelta(days=5), freq="1h", tz="UTC")
    r, px = {}, {}
    for s in syms:
        k = load(f"spot_{s}_1h.parquet", False, ["close"])
        if k is None:
            continue
        c = k.close.reindex(idx)
        r[s], px[s] = np.log(c).diff(), c
    R, PX = pd.DataFrame(r), pd.DataFrame(px)
    # universe of the UTC day containing hour h (U is stamped at 00:00 = start of that day's eligibility)
    Uh = U.reindex(columns=R.columns).reindex(idx.floor("1D")).fillna(False).astype(bool)
    Uh.index = idx
    Rm = R.where(Uh.values)
    n = Rm.notna().sum(axis=1)
    M = Rm.mean(axis=1).where(n >= 30)
    btc = np.log(load("spot_BTCUSDT_1h.parquet", False, ["close"]).close.reindex(idx)).diff()
    return M, btc, PX, Uh


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    M, btc, PX, Uh = basket(lo, hi)
    car = lambda s, h, a, b: float(s.loc[h + a * H: h + b * H].sum())
    uncond = M.rolling(72).sum().shift(-73)          # sum of M over h+2..h+73
    uncond = uncond.loc[(uncond.index >= lo) & (uncond.index <= hi)].mean()
    res = {"partition": partition, "hours_with_basket": int(M.loc[lo:hi].notna().sum()), "unconditional_car72_pct": round(float(uncond * 100), 3)}
    for thr in (-0.04, -0.03, -0.05):
        hits = M.loc[lo:hi][M.loc[lo:hi] <= thr].index
        ev, last = [], None
        for h in hits:
            if last is not None and h < last + 72 * H:
                continue
            last = h
            members = Uh.columns[Uh.loc[h]]
            pe, px = PX.loc[h + H, members], PX.loc[h + 73 * H, members]
            ok = pe.notna() & px.notna()
            simple = float((px[ok] / pe[ok] - 1).mean()) - 0.002
            ev.append(dict(t=h, m0=float(M[h]), h1=float(M.get(h + H, np.nan)), car72=car(M, h, 2, 73), car24=car(M, h, 2, 25),
                           btc72=car(btc, h, 2, 73), btc0=float(btc.get(h, np.nan)), trade_simple_net=simple))
        D = pd.DataFrame(ev)
        if thr == -0.04:
            D.to_csv(ROOT / f"research/experiments/E114_{partition}_events.csv", index=False)
        st = lambda x: dict(n=int(x.notna().sum()), mean_pct=round(float(x.mean() * 100), 2), median_pct=round(float(x.median() * 100), 2),
                            hit=round(float((x > 0).mean()), 3), worst_pct=round(float(x.min() * 100), 2),
                            t=round(float(x.mean() / x.std(ddof=1) * np.sqrt(x.notna().sum())), 2) if x.notna().sum() > 2 else None)
        r = {"events": len(D)}
        if len(D):
            r.update(car72=st(D.car72), car72_minus_uncond=st(D.car72 - uncond), h1=st(D.h1), car24=st(D.car24), btc72=st(D.btc72),
                     trade_simple_net_20bp=st(D.trade_simple_net),
                     dates=[f"{t:%Y-%m-%d %H}h {m * 100:.1f}% -> {c * 100:+.1f}%" for t, m, c in zip(D.t, D.m0, D.car72)])
        res[f"thr_{int(thr * 100)}pct"] = r
    p = res["thr_-4pct"]
    if p["events"] < MIN_EV[partition]:
        res["verdict"] = "insufficient events"
    else:
        gate = 2.0 if partition == "discovery" else 1.65
        res["pass"] = bool(p["car72"]["mean_pct"] > 0 and p["car72"]["t"] >= gate)
    print(json.dumps(res, indent=1, default=str))
    (ROOT / f"research/experiments/E114_{partition}_results.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
