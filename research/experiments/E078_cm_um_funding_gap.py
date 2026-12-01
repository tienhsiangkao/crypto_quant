"""E078 — H060: funding gap between Binance coin-margined (inverse) and USDT-margined perps (spec: REGISTRY H060).

Reproduce: python -m research.experiments.E078_cm_um_funding_gap discovery|validation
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
from src.data.store import PROC
from src.statistics.core import nw_tstat

ROOT = Path(__file__).resolve().parents[2]
WIN = {"discovery": ("2022-07-04", "2023-01-02"), "validation": ("2023-01-02", "2024-12-30")}
COST = 5e-4
CM = ("AAVE ADA ALGO APE APT ATOM AVAX AXS BCH BNB BTC CHZ CRV DOGE DOGS DOT EGLD ENS EOS ETC ETH FIL FTM GALA GMT ICX KNC "
      "LINK LTC MANA MATIC NEAR OP ROSE RUNE SAND SOL SUI THETA TRX UNI VET WIF WLD XLM XMR XRP XTZ ZIL").split()


def read_zips(folder, header_cols):
    out = []
    for f in sorted(folder.glob("*.zip")):
        with zipfile.ZipFile(f) as z:
            raw = z.read(z.namelist()[0]).decode()
        D = pd.read_csv(io.StringIO(raw), header=0 if raw.split(",")[0].strip().isalpha() or raw.startswith(header_cols[0]) else None)
        if D.columns[0] != header_cols[0]:
            D.columns = header_cols[: D.shape[1]]
        out.append(D)
    return pd.concat(out) if out else None


def cm_data(c):
    s = f"{c}USD_PERP"
    F = read_zips(RAW / f"futures/cm/monthly/fundingRate/{s}", ["calc_time", "funding_interval_hours", "last_funding_rate"])
    K = read_zips(RAW / f"futures/cm/monthly/klines/{s}/1d", ["open_time", "open", "high", "low", "close"])
    if F is None or K is None:
        return None, None
    # implied daily rate of each payment = rate x 24 / interval; the daily value is the mean over the day's payments, so a
    # day with missing records in the archive (month ends) is not under-counted (data fix after the first discovery print)
    f = pd.Series((F.last_funding_rate.astype(float) * 24 / F.funding_interval_hours.astype(float)).to_numpy(),
                  index=pd.to_datetime(F.calc_time.astype("int64"), unit="ms", utc=True))
    k = pd.Series(K.close.astype(float).to_numpy(), index=pd.to_datetime(K.open_time.astype("int64"), unit="ms", utc=True) + pd.Timedelta(days=1))
    return f.sort_index(), k[~k.index.duplicated()].sort_index()      # k indexed at the close time (next 00:00 UTC)


def um_data(c):
    for s in (f"{c}USDT", f"1000{c}USDT"):
        fp, kp = PROC / f"um_{s}_funding.parquet", PROC / f"um_{s}_1h.parquet"
        if fp.exists() and kp.exists():
            fr = pd.read_parquet(fp)
            f = fr.funding_rate * 24 / fr.funding_interval_hours
            k = pd.read_parquet(kp, columns=["close"]).close
            k.index = k.index + pd.Timedelta(hours=1)
            k = k[k.index.hour == 0]
            return f, k[~k.index.duplicated()]
    return None, None


def run(partition="discovery"):
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in WIN[partition])
    mondays = pd.date_range(lo, hi, freq="7D", tz="UTC")
    rows, gaps, prev_pos = [], {}, {}
    used = []
    for c in CM:
        fc, kc = cm_data(c)
        fu, ku = um_data(c)
        if fc is None or fu is None:
            continue
        used.append(c)
        days = pd.date_range(lo - pd.Timedelta(days=7), hi + pd.Timedelta(days=7), freq="1D", tz="UTC")
        Fc = fc.groupby(fc.index.floor("1D")).mean().reindex(days)
        Fu = fu.groupby(fu.index.floor("1D")).mean().reindex(days)
        g = Fu - Fc
        gaps[c] = g
        pos_prev = 0.0
        for m in mondays[:-1]:
            nxt = m + pd.Timedelta(days=7)
            past = g.loc[m - pd.Timedelta(days=7): m - pd.Timedelta(days=1)]
            fut = g.loc[m: nxt - pd.Timedelta(days=1)]
            if past.notna().sum() < 5 or fut.notna().sum() < 6 or m not in kc.index or nxt not in kc.index or m not in ku.index or nxt not in ku.index:
                continue                                   # week unscored; the previous position is carried (no cost charged)
            pos = float(np.sign(past.mean()))
            rc, ru = kc[nxt] / kc[m] - 1, ku[nxt] / ku[m] - 1
            wk = fut.mean() * 7                                # weekly gap (mean daily x 7 if a day is missing)
            gross = pos * (wk + rc - ru)
            cost = COST * 2 * abs(pos - pos_prev)          # two legs, |Δposition| per leg
            rows.append(dict(c=c, week=m, pos=pos, gap=wk, basis=rc - ru, gross=gross, net=gross - cost,
                             static=wk + rc - ru, persist=float(np.sign(fut.mean()) == pos)))
            pos_prev = pos
        # exit cost at the end is charged below via the last position per coin
    W = pd.DataFrame(rows)
    last = W.sort_values("week").groupby("c").tail(1)
    W.loc[last.index, "net"] -= COST * 2 * last.pos.abs()
    book = W.groupby("week").agg(n=("c", "size"), net=("net", "mean"), gross=("gross", "mean"), static=("static", "mean"))
    W.to_csv(ROOT / f"research/experiments/E078_{partition}_weeks.csv", index=False)
    book = book[book.n >= 5]
    res = {"partition": partition, "coins": len(used), "weeks": len(book), "coins_per_week": round(float(book.n.mean()), 1),
           "primary": dict(mean_weekly_net_bp=round(float(book.net.mean() * 1e4), 2), t=round(float(nw_tstat(book.net.to_numpy(), 4)), 2),
                           ann_net_pct=round(float(book.net.mean() * 52 * 100), 2)),
           "gross_weekly_bp": round(float(book.gross.mean() * 1e4), 2),
           "static_short_um_weekly_bp": round(float(book.static.mean() * 1e4), 2),
           "static_t": round(float(nw_tstat(book.static.to_numpy(), 4)), 2),
           "mean_abs_gap_ann_pct": round(float(W.gap.abs().mean() * 52 * 100), 2),
           "mean_gap_ann_pct": round(float(W.gap.mean() * 52 * 100), 2),
           "funding_part_weekly_bp": round(float((W.pos * W.gap).mean() * 1e4), 2),
           "basis_part_weekly_bp": round(float((W.pos * W.basis).mean() * 1e4), 2),
           "sign_persistence": round(float(W.persist.mean()), 3), "position_flip_rate": None, "by_coin": {}, "by_year": {}}
    for c in ("BTC", "ETH"):
        w = W[W.c == c]
        if len(w):
            res["by_coin"][c] = dict(weeks=len(w), net_bp=round(float(w.net.mean() * 1e4), 2), t=round(float(nw_tstat(w.net.to_numpy(), 4)), 2),
                                     gap_ann_pct=round(float(w.gap.mean() * 52 * 100), 2))
    for y, b in book.groupby(book.index.year):
        res["by_year"][str(y)] = dict(weeks=len(b), net_bp=round(float(b.net.mean() * 1e4), 2), t=round(float(nw_tstat(b.net.to_numpy(), 4)), 2))
    flips = W.sort_values(["c", "week"]).groupby("c").pos.apply(lambda s: (s.diff().abs() > 0).mean())
    res["position_flip_rate"] = round(float(flips.mean()), 3)
    print(json.dumps(res, indent=1, default=str))
    (ROOT / f"research/experiments/E078_{partition}_results.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
