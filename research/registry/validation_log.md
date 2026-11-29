# Validation Log (append-only)

Every confirmatory test on the VALIDATION partition (2023-01-01 .. 2024-12-31) is one row.
The family below is the multiple-testing family for BH/Holm.

| # | Date | Hypothesis | Code commit | Statistic (pooled) | Discovery | Validation | p (sign-flip, 1-sided) | Per asset (BTC / ETH / ETHBTC) | Verdict |
|---|------|-----------|-------------|--------------------|-----------|------------|------------------------|-------------------------------|---------|
| V1 | 2026-11-29 | H001 | d8828a3 | ρ24 | −0.0243 | −0.0166 | 0.020 | −0.027 / −0.022 / −0.001 | REPLICATED |
| V2 | 2026-11-29 | H002 | d8828a3 | b(S→y24) | 0.1052 | 0.0714 | 0.030 | 0.116 / 0.091 / 0.008 | REPLICATED |
| V3 | 2026-11-29 | H003 | d8828a3 | D(low−high) | 0.0480 | 0.0331 | 0.027 | 0.048 / 0.075 / −0.023 | REPLICATED |

Family after V1–V3 (m=3): BH q-values 0.030 / 0.030 / 0.030; Holm-adjusted p: 0.060 / 0.060 / 0.060
(Holm at α=0.05 would NOT reject; BH at q=0.10 rejects all — protocol uses BH q≤0.10).
Raw output: `research/experiments/E005_validation_results.json`.

Notes: effects in validation are concentrated in the USDT pairs; ETHBTC shows none of the three.
For H001 this matches the registered secondary prediction (ii). For H002/H003 it is a weakening
in the relative-value pair that the hypotheses did not predict.

## Holdout tests (2025-01-01 .. 2026-10-31), code commit aff6a73, run 2026-11-29

| # | Hypothesis | Discovery | Validation | Holdout | p (1-sided) | Per asset (BTC / ETH / ETHBTC) | Holdout verdict |
|---|-----------|-----------|------------|---------|-------------|-------------------------------|-----------------|
| HO1 | H001 ρ24 | −0.0243 | −0.0166 | +0.0053 | 0.70 | +0.008 / −0.003 / +0.011 | FAILED (falsification criterion met: pooled ≥ 0) |
| HO2 | H002 b | 0.1052 | 0.0714 | 0.0540 | 0.075 | 0.050 / 0.074 / 0.038 | INCONCLUSIVE (size ok, p > 0.05) |
| HO3 | H003 D | 0.0480 | 0.0331 | 0.0331 | 0.030 | 0.020 / 0.027 / 0.052 | REPLICATED |
| HO4 | H002-S1 portfolio net SR (base) | 1.07 | 1.09 | −0.22 | shift-null p 0.36 / 0.21 | BTC −0.59, ETH +0.17 (gross 0.18 / 0.53) | FALSIFIED (net SR ≤ 0) |

Holdout status after HO1–HO4: spent for the hourly momentum / reversal / volatility-regime family.
Any new hypothesis in that family that was conceived after seeing these results can only be
confirmed PROSPECTIVELY (2026-11 onward). The holdout remains unspent for unrelated families
(funding/basis, cross-sectional, microstructure), subject to the same single-test rule.
