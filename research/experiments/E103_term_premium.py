"""E103 — H089: Binance quarterly basis exceeds the perp funding later realized (term premium) (spec: REGISTRY H089).

Reproduce: python -m research.experiments.E103_term_premium discovery|validation
"""
import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

import src  # noqa: F401
from src.data.binance_archive import RAW
from src.data.store import KCOLS, PROC, _to_utc
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2020-01-01", "2022-12-31"), "validation": ("2023-01-01", "2024-12-31")}
COST = 0.0020


def contract(sym):
    fs = sorted((RAW / f"futures/um/monthly/klines/{sym}/1d").glob("*.zip"))
    if not fs:
        return None
    parts = []
    for f in fs:
        with zipfile.ZipFile(f) as z:
            raw = z.read(z.namelist()[0])
        k = pd.read_csv(io.BytesIO(raw), header=0 if raw[:1].isalpha() else None)
        k.columns = KCOLS[: k.shape[1]]
        parts.append(k)
    k = pd.concat(parts).drop_duplicates("open_time").sort_values("open_time")
    k["t_close"] = pd.DatetimeIndex(_to_utc(k.close_time.astype("int64") + 1)).floor("1h")
    return k


def perp(coin):
    c = pd.read_parquet(PROC / f"um_{coin}_1h.parquet", columns=["close"]).close
    c.index = c.index + pd.Timedelta(hours=1)
    f = pd.read_parquet(PROC / f"um_{coin}_funding.parquet").funding_rate
    return c[~c.index.duplicated()], f


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    rows, per = [], []
    for coin in ("BTCUSDT", "ETHUSDT"):
        P, F = perp(coin)
        cf = F.cumsum()
        for d in sorted((RAW / "futures/um/monthly/klines").glob(f"{coin}_*")):
            k = contract(d.name)
            if k is None or len(k) < 20:
                continue
            exp = pd.to_datetime(d.name.split("_")[1], format="%y%m%d").tz_localize("UTC")          # yymmdd expiry date
            last = k[pd.DatetimeIndex(_to_utc(k.open_time.astype("int64"))).normalize() == exp]
            if last.empty:
                continue
            T = exp + pd.Timedelta(hours=8)                              # delivery at 08:00 UTC: last close = settlement
            k = k[pd.DatetimeIndex(k.t_close) <= exp]                    # earlier rows; settlement row handled via QT
            if not (lo <= T <= hi + pd.Timedelta(days=1)):
                continue
            QT, PT = float(last.close.iloc[-1]), P.get(T, np.nan)
            if not np.isfinite(PT):
                continue
            q = pd.Series(k.close.astype(float).values, index=pd.DatetimeIndex(k.t_close))
            q = q[q.index.hour == 0]
            for t, Qd in q.items():
                tau = (T - t) / pd.Timedelta(days=1)
                Pd = P.get(t, np.nan)
                if not (14 <= tau <= 90) or not np.isfinite(Pd):
                    continue
                fund = float(cf.loc[:T].iloc[-1] - cf.loc[:t].iloc[-1])
                f30 = float(F[(F.index > t - pd.Timedelta(days=30)) & (F.index <= t)].sum()) * 365 / 30
                b = np.log(Qd / Pd)
                pi = b - np.log(QT / PT) - fund
                rows.append(dict(day=t, coin=coin, contract=d.name, tau=tau, basis_ann=b * 365 / tau, fund_ann=fund * 365 / tau,
                                 f30_ann=f30, pi=pi, pi_ann=pi * 365 / tau, conv=b - np.log(QT / PT)))
    D = pd.DataFrame(rows)
    D.to_csv(ROOT / f"research/experiments/E103_{partition}_rows.csv", index=False)
    daily = D.groupby("day").pi_ann.mean()
    res = {"partition": partition, "contracts": int(D.contract.nunique()), "obs": len(D), "days": len(daily),
           "mean_basis_ann_pct": round(float(D.basis_ann.mean() * 100), 2), "mean_realized_funding_ann_pct": round(float(D.fund_ann.mean() * 100), 2),
           "primary": dict(mean_pi_ann_pct=round(float(daily.mean() * 100), 2), t_nw90=round(float(nw_tstat(daily.values, 90)), 2),
                           share_days_positive=round(float((daily > 0).mean()), 3))}
    res["by_coin"] = {c: dict(mean_pi_ann_pct=round(float(g.groupby("day").pi_ann.mean().mean() * 100), 2),
                              t=round(float(nw_tstat(g.groupby("day").pi_ann.mean().values, 90)), 2)) for c, g in D.groupby("coin")}
    E = D.loc[D.groupby("contract").apply(lambda g: (g.tau - 60).abs().idxmin(), include_groups=False)]
    net = E.pi - COST
    res["per_contract_tau60"] = dict(n=len(E), mean_pct=round(float(net.mean() * 100), 3), median_pct=round(float(net.median() * 100), 3),
                                     worst_pct=round(float(net.min() * 100), 3), hit=round(float((net > 0).mean()), 3),
                                     t_iid=round(float(net.mean() / net.std(ddof=1) * np.sqrt(len(net))), 2),
                                     mean_basis_ann_pct=round(float(E.basis_ann.mean() * 100), 2), mean_fund_ann_pct=round(float(E.fund_ann.mean() * 100), 2))
    s = np.sign(D.basis_ann - D.f30_ann)
    cond = (s * D.pi_ann).groupby(D.day).mean()
    res["conditional_sign"] = dict(mean_pct=round(float(cond.mean() * 100), 2), t_nw90=round(float(nw_tstat(cond.values, 90)), 2),
                                   share_long_basis=round(float((s > 0).mean()), 3))
    res["by_contract"] = {r.contract: dict(tau=round(r.tau, 0), basis_ann_pct=round(r.basis_ann * 100, 1), fund_ann_pct=round(r.fund_ann * 100, 1),
                                           pi_pct=round(r.pi * 100, 2)) for r in E.itertuples()}
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E103_{partition}_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
