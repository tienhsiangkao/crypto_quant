"""E050 — H037: BTC leads small alts by an hour (spec: REGISTRY H037).

Reproduce: python -m research.experiments.E050_btc_lead_lag discovery|validation|holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

import src  # noqa: F401
from src.data.store import HOLD, LOG, PROC

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2020-03-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01"),
       "holdout": ("2025-01-01", "2026-11-01")}
COST = 5e-4


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tum_*_1h\tH037 final holdout test (registry)\n")
    warm = lo - pd.Timedelta(days=40)
    C, V = {}, {}
    files = sorted(PROC.glob("um_*_1h.parquet"))
    if ho:
        have = {f.name for f in files}
        files += [f for f in sorted(HOLD.glob("um_*_1h.parquet")) if f.name not in have]
    for f in files:
        s = f.name.split("_")[1]
        k = pd.read_parquet(f, columns=["close", "quote_volume"])
        if ho and f.parent == PROC and (HOLD / f.name).exists():
            k = pd.concat([k, pd.read_parquet(HOLD / f.name, columns=["close", "quote_volume"])])
        k = k[(k.index >= warm) & (k.index < hi)]
        if len(k):
            C[s], V[s] = k.close[~k.index.duplicated()], k.quote_volume[~k.index.duplicated()]
    idx = pd.date_range(warm, hi - pd.Timedelta(hours=1), freq="h")
    C, V = pd.DataFrame(C).reindex(idx), pd.DataFrame(V).reindex(idx)
    R = np.log(C).diff()
    dv = V.resample("1D").sum(min_count=1).rolling(30, min_periods=20).mean().shift(1)
    age = C.notna().resample("1D").sum().cumsum().shift(1)          # hours of history up to the previous day
    rank = dv.where(age >= 30 * 24).rank(axis=1, ascending=False)
    rank_h = rank.reindex(idx.floor("1D")).set_axis(idx)
    btc = R["BTCUSDT"]
    small = R.where((rank_h >= 51) & (rank_h <= 200)).mean(axis=1)
    large = R.where((rank_h >= 2) & (rank_h <= 50)).mean(axis=1)
    win = (idx >= lo) & (idx < hi)
    res = {"partition": partition, "hours": int(win.sum()),
           "small_n_mean": round(float(((rank_h >= 51) & (rank_h <= 200) & R.notna()).sum(axis=1)[win].mean()), 1)}

    def lag_reg(basket):
        df = pd.DataFrame({"y": basket.shift(-1), "btc": btc, "own": basket})[win].dropna()
        m = sm.OLS(df.y, sm.add_constant(df[["btc", "own"]])).fit(cov_type="HAC", cov_kwds={"maxlags": 24})
        return dict(coef_btc=round(float(m.params["btc"]), 4), t_btc=round(float(m.tvalues["btc"]), 2),
                    coef_own=round(float(m.params["own"]), 4), t_own=round(float(m.tvalues["own"]), 2), n=len(df))

    res["primary_small"] = lag_reg(small)
    res["large"] = lag_reg(large)
    # economics: small basket in h+1 with sign of BTC(h) when |BTC(h)| > 1%
    sig = np.sign(btc).where(btc.abs() > 0.01, 0.0)
    pnl = (sig * small.shift(-1))[win].dropna()
    trades = (sig[win] != 0).sum()
    gross = float(pnl[sig[win].reindex(pnl.index) != 0].mean()) if trades else np.nan
    res["timing_trade"] = dict(trades=int(trades), gross_bp_per_trade=round(gross * 1e4, 2),
                               breakeven_cost_bp_per_side=round(gross * 1e4 / 2, 2), hit=round(float((pnl[pnl != 0] > 0).mean()), 3))
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E050_{partition}_results.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
