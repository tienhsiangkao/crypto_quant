"""E040 — H026: the 07:00-08:00 UTC move on monthly expiry Fridays reverses (spec: REGISTRY H026).

Reproduce: python -m research.experiments.E040_expiry_window discovery|validation|holdout
"""
import datetime as dt
import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

import src  # noqa: F401
from src.data.binance_archive import fetch, remote_path
from src.data.store import HOLD, KCOLS, LOG, PROC, _to_utc

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2018-01-01", "2023-01-01"), "validation": ("2023-01-01", "2025-01-01"),
       "holdout": ("2025-01-01", "2026-11-01")}
COINS = ("BTCUSDT", "ETHUSDT")
COST = 5e-4


def last_fridays(lo, hi):
    out = []
    for m in pd.date_range(lo, hi, freq="MS", tz="UTC"):
        end = m + pd.offsets.MonthEnd(0)
        d = end - pd.Timedelta(days=(end.weekday() - 4) % 7)
        if lo <= d < hi:
            out.append(d.normalize())
    return out


def prices(sym, partition, lo, hi):
    c = pd.read_parquet(PROC / f"spot_{sym}_1m.parquet", columns=["close"]).close
    if partition == "holdout":
        c = pd.concat([c, pd.read_parquet(HOLD / f"spot_{sym}_1m.parquet", columns=["close"]).close])
    c = c[(c.index >= lo - pd.Timedelta(days=40)) & (c.index < hi + pd.Timedelta(days=1))]
    c.index = c.index + pd.Timedelta(minutes=1)          # price at time T = close of the bar ending at T
    return c[~c.index.duplicated(keep="last")]


def window_stats(P, days, start_h, utc_offset_h=None):
    """w = log P(start+1h)/P(start); p = log P(start+3h)/P(start+1h); sigma = 30d hourly std (before the day)."""
    h = np.log(P[P.index.minute == 0]).diff()
    sig = h.rolling(24 * 30, min_periods=24 * 20).std().resample("1D").last().shift(1)
    rows = []
    for d in days:
        st = d + pd.Timedelta(hours=start_h if utc_offset_h is None else start_h - utc_offset_h(d))
        t = [st, st + pd.Timedelta(hours=1), st + pd.Timedelta(hours=3)]
        if not all(x in P.index for x in t) or d not in sig.index:
            continue
        a, b, c = (float(P[x]) for x in t)
        rows.append(dict(day=d, w=np.log(b / a), p=np.log(c / b), sig=float(sig[d])))
    return pd.DataFrame(rows).set_index("day")


def london_offset(d):
    return int(pd.Timestamp(d.date()).tz_localize("Europe/London").utcoffset().total_seconds() // 3600)


def quarterly_basis(exp_days):
    """Binance USDT-M quarterly (fallback COIN-M) basis 7 days before expiry, annualized, per coin."""
    out = {}
    for d in exp_days:
        if d.month % 3:
            continue
        t = d - pd.Timedelta(days=7) + pd.Timedelta(hours=8)
        tag = d.strftime("%y%m%d")
        for coin in COINS:
            for market, sym in (("um", f"{coin}_{tag}"), ("cm", f"{coin[:-1]}_{tag}")):
                period = t.strftime("%Y-%m")
                fetch(market, "klines", sym, "1h", period, "monthly")
                p = remote_path(market, "klines", sym, "1h", period, "monthly")[1]
                if not p.exists():
                    continue
                raw = zipfile.ZipFile(p).read(zipfile.ZipFile(p).namelist()[0])
                k = pd.read_csv(io.BytesIO(raw), header=0 if raw[:1].isalpha() else None)
                k.columns = KCOLS[: k.shape[1]]
                k.index = _to_utc(k["open_time"]) + pd.Timedelta(hours=1)
                if t in k.index:
                    out[(d, coin)] = (float(k.close[t]), market)
                    break
    return out


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    if partition == "holdout":
        with LOG.open("a") as fh:
            fh.write(f"{pd.Timestamp.utcnow().isoformat()}\tspot_BTCUSDT_1m, spot_ETHUSDT_1m\tH026 final holdout test (registry)\n")
    exp = last_fridays(lo, hi)
    fridays = [d for d in pd.date_range(lo, hi - pd.Timedelta(days=1), freq="W-FRI", tz="UTC") if d not in exp]
    P = {c: prices(c, partition, lo, hi) for c in COINS}
    res = {"partition": partition, "n_exp": len(exp), "n_ctrl": len(fridays)}

    def block(start_h, offset=None, label="deribit"):
        S = {}
        for c in COINS:
            e = window_stats(P[c], exp, start_h, offset).assign(kind="EXP")
            f = window_stats(P[c], fridays, start_h, offset).assign(kind="CTRL")
            S[c] = pd.concat([e, f])
            S[c]["s"] = -np.sign(S[c].w) * S[c].p / (S[c].sig * np.sqrt(2))
            S[c]["fade_bp"] = -np.sign(S[c].w) * S[c].p * 1e4
            S[c]["absw"] = S[c].w.abs() / S[c].sig
        A = pd.concat(S.values()).groupby(level=0).agg(s=("s", "mean"), fade_bp=("fade_bp", "mean"), absw=("absw", "mean"),
                                                         w_bp=("w", lambda x: x.mean() * 1e4), kind=("kind", "first"))
        e, f = A[A.kind == "EXP"], A[A.kind == "CTRL"]
        q = e[e.index.month % 3 == 0]
        tt = stats.ttest_ind(e.s, f.s, equal_var=False, nan_policy="omit")
        tq = stats.ttest_ind(q.s, f.s, equal_var=False, nan_policy="omit")
        out = dict(primary_diff=round(float(e.s.mean() - f.s.mean()), 4), t=round(float(tt.statistic), 2), n_exp=len(e), n_ctrl=len(f),
                   s_exp=round(float(e.s.mean()), 4), s_ctrl=round(float(f.s.mean()), 4),
                   quarterly_diff=round(float(q.s.mean() - f.s.mean()), 4), quarterly_t=round(float(tq.statistic), 2), n_q=len(q),
                   absw_exp=round(float(e.absw.mean()), 3), absw_ctrl=round(float(f.absw.mean()), 3),
                   absw_t=round(float(stats.ttest_ind(e.absw, f.absw, equal_var=False, nan_policy="omit").statistic), 2),
                   w_bp_exp=round(float(e.w_bp.mean()), 1), w_bp_q=round(float(q.w_bp.mean()), 1), w_bp_ctrl=round(float(f.w_bp.mean()), 1),
                   fade_bp_exp=round(float(e.fade_bp.mean()), 1), fade_bp_ctrl=round(float(f.fade_bp.mean()), 1),
                   fade_net_bp_exp=round(float(e.fade_bp.mean() - 2 * COST * 1e4), 1),
                   fade_hit_exp=round(float((e.fade_bp > 0).mean()), 3))
        return out, S

    res["deribit_0700_0800"], S = block(7)
    res["cme_1500_1600_london"], _ = block(15, london_offset)
    # (b) directional vs quarterly basis 7 days before expiry
    B = quarterly_basis(exp)
    rows = []
    for (d, c), (fpx, mk) in B.items():
        t = d - pd.Timedelta(days=7) + pd.Timedelta(hours=8)
        if t in P[c].index and d in S[c].index:
            basis = (fpx / float(P[c][t]) - 1) * 365 / 7
            rows.append(dict(day=d, coin=c, market=mk, basis_ann=basis, w_bp=float(S[c].loc[d, "w"]) * 1e4))
    Bq = pd.DataFrame(rows)
    if len(Bq):
        res["quarterly_basis"] = dict(n=len(Bq), mean_basis_ann=round(float(Bq.basis_ann.mean()), 3),
                                      corr_basis_w=round(float(Bq.basis_ann.corr(Bq.w_bp)), 3),
                                      w_bp_when_basis_pos=round(float(Bq[Bq.basis_ann > 0].w_bp.mean()), 1),
                                      n_pos=int((Bq.basis_ann > 0).sum()))
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E040_{partition}_results.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
