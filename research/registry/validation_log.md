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
