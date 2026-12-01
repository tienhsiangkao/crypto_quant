"""E079 — H061: stablecoin net issuance predicts BTC returns (spec: REGISTRY H061).

Reproduce: python -m research.experiments.E079_stablecoin_issuance discovery|validation|holdout
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

import src  # noqa: F401
from src.data.store import HOLD, LOG, PROC
from src.data.xs_panel import build

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2018-01-01", "2022-12-19"), "validation": ("2023-01-02", "2024-12-24"), "holdout": ("2025-01-06", "2026-10-24")}
COST = 5e-4


def btc_prices(ho):
    k = pd.read_parquet(PROC / "spot_BTCUSDT_1h.parquet", columns=["close"]).close
    if ho:
        k = pd.concat([k, pd.read_parquet(HOLD / "spot_BTCUSDT_1h.parquet", columns=["close"]).close])
    k.index = k.index + pd.Timedelta(hours=1)
    p = k[k.index.hour == 0]
    return p[~p.index.duplicated()].asfreq("1D")


def ols(y, X, lags=4):
    m = sm.OLS(y, sm.add_constant(X), missing="drop").fit(cov_type="HAC", cov_kwds={"maxlags": lags})
    return m


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    ho = partition == "holdout"
    S = pd.read_parquet(PROC / "stablecoin_supply_daily.parquet")
    if ho:
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tstablecoin_supply_daily, spot_BTCUSDT_1h, spot_1h_top50\tH061 final holdout test (registry)\n")
        S = pd.concat([S, pd.read_parquet(HOLD / "stablecoin_supply_daily.parquet")])
    S = S[~S.index.duplicated()].asfreq("1D")
    lS = np.log(S)
    G7 = lS.shift(1) - lS.shift(8)
    G30 = lS.shift(1) - lS.shift(31)
    p = btc_prices(ho)
    lp = np.log(p)
    D = pd.DataFrame({"g7": G7["all"], "g7_usdt": G7["usdt"], "g7_usdc": G7["usdc"], "g30": G30["all"]}).reindex(p.index)
    D["y7"] = lp.shift(-7) - lp
    D["y30"] = lp.shift(-30) - lp
    D["past7"] = lp - lp.shift(7)
    D["s7"] = p.shift(-7) / p - 1
    X = build(top_n=50, rank_min=1, symbols="all", include_holdout=ho, hold_only_symbols=ho)
    U, R = X["U"], X["R"]
    ew = R.where(U.shift(1, fill_value=False)).mean(axis=1)            # day-d EW log return of members fixed at d-1
    D["ew7"] = ew.shift(-1).rolling(7).sum().shift(-6).reindex(D.index)
    mondays = [d for d in D.index if d.weekday() == 0 and lo <= d <= hi]   # hi chosen so targets end inside the partition
    W = D.loc[mondays]
    res = {"partition": partition, "weeks": int(W.dropna(subset=["g7", "y7"]).shape[0]),
           "g7_mean_pct": round(float(W.g7.mean() * 100), 3), "g7_std_pct": round(float(W.g7.std() * 100), 3)}
    m = ols(W.y7, W.g7)
    res["primary"] = dict(slope=round(float(m.params["g7"]), 3), t=round(float(m.tvalues["g7"]), 2), r2=round(float(m.rsquared), 4),
                          bp_per_1sd=round(float(m.params["g7"] * W.g7.std() * 1e4), 1))
    m2 = ols(W.y7, W[["g7", "past7"]])
    res["control_past7"] = dict(slope=round(float(m2.params["g7"]), 3), t=round(float(m2.tvalues["g7"]), 2),
                                past7_coef=round(float(m2.params["past7"]), 3), past7_t=round(float(m2.tvalues["past7"]), 2),
                                corr_g7_past7=round(float(W.g7.corr(W.past7)), 3))
    for c in ("g7_usdt", "g7_usdc"):
        w = W.dropna(subset=[c, "y7"])
        if len(w) > 20:
            mm = ols(w.y7, w[c])
            res[c] = dict(weeks=len(w), slope=round(float(mm.params[c]), 3), t=round(float(mm.tvalues[c]), 2))
    w = W.dropna(subset=["g7", "ew7"])
    mm = ols(w.ew7, w.g7)
    res["top50_ew"] = dict(weeks=len(w), slope=round(float(mm.params["g7"]), 3), t=round(float(mm.tvalues["g7"]), 2))
    Dd = D[(D.index >= lo) & (D.index <= hi)].dropna(subset=["g30", "y30"])
    mm = ols(Dd.y30, Dd.g30, 30)
    res["g30_daily"] = dict(days=len(Dd), slope=round(float(mm.params["g30"]), 3), t=round(float(mm.tvalues["g30"]), 2))
    res["by_year"] = {}
    for y, g in W.groupby(W.index.year):
        g = g.dropna(subset=["g7", "y7"])
        if len(g) > 10:
            mm = ols(g.y7, g.g7)
            res["by_year"][str(y)] = dict(weeks=len(g), slope=round(float(mm.params["g7"]), 3), t=round(float(mm.tvalues["g7"]), 2))
    # timing book: long when G7 above its trailing 52-week median (weekly sample incl. pre-window history)
    allW = D[[d.weekday() == 0 for d in D.index]]
    med = allW.g7.rolling(52, min_periods=26).median().shift(1)
    on = (allW.g7 > med).astype(float).where(med.notna()).reindex(W.index)
    Wb = W.assign(on=on).dropna(subset=["on", "s7"])
    pnl = Wb.on * Wb.s7 - COST * Wb.on.diff().abs().fillna(Wb.on.iloc[0])
    res["timing_book"] = dict(weeks=len(Wb), share_on=round(float(Wb.on.mean()), 3),
                              ann_pct=round(float(pnl.mean() * 52 * 100), 1), sharpe=round(float(pnl.mean() / pnl.std() * np.sqrt(52)), 2),
                              buyhold_ann_pct=round(float(Wb.s7.mean() * 52 * 100), 1),
                              buyhold_sharpe=round(float(Wb.s7.mean() / Wb.s7.std() * np.sqrt(52)), 2),
                              on_mean_bp=round(float(Wb.s7[Wb.on == 1].mean() * 1e4), 1), off_mean_bp=round(float(Wb.s7[Wb.on == 0].mean() * 1e4), 1))
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E079_{partition}_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
