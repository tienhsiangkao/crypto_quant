"""E036 — Break-even trading cost per strategy and period, from saved results (no new data reads).

For a strategy with annual pre-cost return G (price + funding), annual one-sided turnover T (sum of |dw|)
and annual volatility V (net vol, ~ unaffected by costs):
  break-even cost per side      c0   = G / T
  cost for net Sharpe of 0.5    c05  = (G - 0.5 V) / T
reported in basis points. Inputs: E006 (H002-S1), E009 (H004-S, H016, H021b), E018 (H007-S, H021a).
Reproduce: python -m research.experiments.E036_breakeven_costs
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXP = ROOT / "research/experiments"


def row(name, part, G, T, V):
    return dict(strategy=name, period=part, pre_cost_ann=round(G, 4), turnover_ann=round(T, 1), vol_ann=round(V, 4),
                breakeven_bp=round(1e4 * G / T, 1) if T else None,
                sharpe05_bp=round(1e4 * (G - 0.5 * V) / T, 1) if T else None)


def main():
    out = []
    names = {"discovery": "2020–22", "validation": "2023–24", "holdout": "2025–26"}
    for part in ("discovery", "validation", "holdout"):
        f = EXP / f"E006_{part}_results.json"
        if f.exists():
            r = json.loads(f.read_text())
            for a, o in r["assets"].items():
                b = o["base_band0.25"]
                G = b["net_ann_ret"] + b["ann_cost"]          # pre-cost incl. funding
                out.append(row(f"H002-S1 hourly trend ({a[:3]})", names[part], G, b["ann_turnover"], b["ann_vol"]))
    for tag, name in (("E009", "H004-S funding book, top-40"), ("E009_tail", "H016 funding book, small perps"),
                      ("E009_tail_gated", "H021b small-perp funding, gated"), ("E018", "H007-S X-sectional momentum"),
                      ("E018_gated", "H021a X-sectional momentum, gated")):
        for part in ("discovery", "validation"):
            f = EXP / f"{tag}_{part}_results.json"
            if not f.exists():
                continue
            b = json.loads(f.read_text())["base"]
            G = b["net_ann"] + b["cost_ann"]
            V = abs(b["net_ann"] / b.get("net_sr", b.get("sharpe"))) if b.get("net_sr", b.get("sharpe")) else 0.0
            out.append(row(name, names[part], G, b["turnover_ann"], V))
    for o in out:
        print(f'{o["strategy"]:38s} {o["period"]:8s} pre-cost {o["pre_cost_ann"]:+7.1%}  turnover {o["turnover_ann"]:6.0f}x  '
              f'break-even {o["breakeven_bp"]:6.1f} bp/side  for SR 0.5: {o["sharpe05_bp"]:6.1f} bp/side')
    (EXP / "E036_results.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
