"""E007 — Adversarial diagnostics for H002-S1 on DISCOVERY+VALIDATION (already-seen data; no holdout).
(a) execution delay 1..6 bars; (b) single-lookback components; (c) long-only / short-only legs;
(d) sub-period stability by half-year.  Reproduce: python -m research.experiments.E007_tsmom_adversarial
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from src.backtesting.hourly_bt import run, summary
from src.data.store import load
from src.signals.hourly import hourly_returns, sigma, window_sum

ROOT = Path(__file__).resolve().parents[2]
res = {}
for a in ["BTCUSDT", "ETHUSDT"]:
    df = load("spot", a, "1m")
    r = hourly_returns(df[df.index >= "2017-10-01"])
    sig = sigma(r.values)
    sa = sig * np.sqrt(8760)
    lev = np.minimum(2, 0.40 / sa)
    px = load("um", a, "1h").close
    fu = pd.read_parquet(ROOT / f"data/processed/um_{a}_funding.parquet").funding_rate
    def sr(S, delay=1, mode="both"):
        w = np.clip(S / 2, -1, 1) * lev
        if mode == "long": w = np.maximum(w, 0)
        if mode == "short": w = np.minimum(w, 0)
        bt = run(px, pd.Series(w, r.index).reindex(px.index), 5.5, fu, band=0.25, delay=delay)
        return round(summary(bt)["net_sharpe"], 2), bt
    S = np.mean([window_sum(r.values, L) / (sig * np.sqrt(L)) for L in (12, 24, 72, 168)], axis=0)
    o = {"delay": {d: sr(S, d)[0] for d in (1, 2, 3, 6, 12)},
         "single_L": {L: sr(window_sum(r.values, L) / (sig * np.sqrt(L)))[0] for L in (12, 24, 72, 168, 336)},
         "legs": {m: sr(S, mode=m)[0] for m in ("long", "short")}}
    bt = sr(S)[1]
    hy = bt.groupby([bt.index.year, (bt.index.month - 1) // 6]).net
    o["half_year_net_sr"] = {f"{y}H{h+1}": round(g.mean() / g.std() * np.sqrt(8760), 2) for (y, h), g in hy}
    res[a] = o
    print(a, json.dumps(o))
(ROOT / "research/experiments/E007_results.json").write_text(json.dumps(res, indent=1))
