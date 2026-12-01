"""E093 — H075: relative downside beta to BTC earns a premium (spec: REGISTRY H075). Rows from E092.

Reproduce: python -m research.experiments.E093_downside_beta discovery|validation|holdout
"""
import json
import sys
from pathlib import Path

import src  # noqa: F401
from research.experiments.E092_52w_high import book, panel_rows, slope_stats

ROOT = Path(__file__).resolve().parents[2]


def run(partition="discovery"):
    D = panel_rows(partition, "H075 final holdout test (registry)")
    D["dbeta"] = D.beta_dn - D.beta
    D["ubeta"] = D.beta_up - D.beta
    W = D.dropna(subset=["dbeta"])
    g = W.groupby("month")
    res = {"partition": partition, "months_ge20": int((g.size() >= 20).sum()), "coins_per_month": round(float(g.size().mean()), 1),
           "median_beta": round(float(W.beta.median()), 2), "median_beta_dn": round(float(W.beta_dn.median()), 2),
           "median_dbeta": round(float(W.dbeta.median()), 3)}
    b, s = slope_stats(W, ["dbeta"])
    res["primary"] = s["dbeta"]
    res["by_year_pct"] = {int(y): round(float(x.mean() * 100), 2) for y, x in b.dbeta.groupby(b.index.year)}
    res["beta_dn_alone"] = slope_stats(W, ["beta_dn"])[1]["beta_dn"]
    res["beta_alone"] = slope_stats(W, ["beta"])[1]["beta"]
    res["upside_rel_beta"] = slope_stats(W, ["ubeta"])[1]["ubeta"]
    res["joint_dbeta_beta_ivol_age"] = slope_stats(W, ["dbeta", "beta", "ivol", "logage"])[1]
    res["book_top_minus_bottom_dbeta_simple"] = book(W, "dbeta")
    print(json.dumps(res, indent=1))
    (ROOT / f"research/experiments/E093_{partition}_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "discovery")
