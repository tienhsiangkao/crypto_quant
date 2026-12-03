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

## Validation tests — funding family (run 2026-11-29, code commit e8b12d9)

| # | Hypothesis | Statistic | Discovery | Validation | Test | Verdict |
|---|-----------|-----------|-----------|------------|------|---------|
| V5 | H004 | Q1−Q5 3d price spread | +71.7 bp (t 2.72) | −2.3 bp (t −0.13) | NW t ≥ 1.65 required | REJECTED (falsification met: spread ≤ 0) |
| V6 | H004-S1 | net SR (base) | 1.79 | −0.53 (opt 0.05, pess −1.76) | ≥ 0.5 required | REJECTED (falsified: ≤ 0) |

Decomposition of V6: price leg +0.4%/yr, funding leg +9.3%/yr, costs −16.9%/yr (turnover 113×).
By year: 2023 SR 0.05, 2024 SR −1.04. Permutation p = 0.005 despite negative net: the null
(random cross-sectional books) also pays costs but earns no funding, so "better than random"
≠ "profitable". Lesson recorded in research/findings/F004.

Validation family now m = 5 statistical tests (V1, V2, V3, V5 + strategy V6 tracked separately).
BH over {V1 0.020, V2 0.030, V3 0.027, V5 ≈0.55}: V1–V3 remain at q ≈ 0.04.
H004 holdout NOT used (failed validation). Holdout remains unspent for the funding family.

## Carry family (run 2026-11-29, code 0829e01 + registration 2fdfd0d); each result reproduced in 2 fresh processes

| # | Hypothesis | Discovery | Validation 2023–24 | Holdout 2025-01..2026-10 | Verdict |
|---|-----------|-----------|--------------------|--------------------------|---------|
| V7 | C001-S BTC/ETH cash-and-carry, net/yr (base) | 16.0% (wSR 4.4, DD −0.8%) | **10.3%** (wSR 7.5, DD −1.6%) ≥ 5% hurdle → PASS | — | REPLICATED (validation) |
| HO5 | C001-S | — | — | **3.77%** (wSR 8.1, DD −0.5%) < 4.0% hurdle, ≥ 2% | INCONCLUSIVE (holdout): positive but no excess over risk-free |

By year: 2020 13.2%, 2021 32.4%, 2022 2.5%, 2023 8.2%, 2024 12.5%, 2025 4.8%, 2026 (10 mo) 2.2%.
Holdout status: now spent for the funding/carry family as well.

## Cross-sectional family (run 2026-11-29, registration commit c89d4f7)

| # | Hypothesis | Discovery | Validation 2023–24 | Verdict |
|---|-----------|-----------|--------------------|---------|
| V8 | H007 FM slope (bp/7d) | 212.4 (t 3.30) | 24.4 (t 0.47); 2023 −10, 2024 +60; decile median −12.7 bp; ex-top-5 −24 | NOT REPLICATED (success needs ≥ 71 & t ≥ 1.65; not falsified since > 0) |
| V9 | H007-S net SR (base) | 1.50 | 0.07 (opt 0.32, pess −0.47); gross 8.6%/yr, costs 8.5%/yr; 2023 −0.96, 2024 +0.83 | NOT REPLICATED (needs ≥ 0.5; not falsified since > 0) |

Holdout NOT used for H007/H007-S → remains unspent for the cross-sectional family.

## Long-tail family (run 2026-11-29, registration commits f875a3f (H008) and d04e1da (H009))

| # | Hypothesis | Discovery | Validation 2023–24 | Verdict |
|---|-----------|-----------|--------------------|---------|
| V10 | H008 tail momentum, slope ranks 51–200 | −144.9 bp (t −2.62) | −54.3 bp (t −1.35) | FALSIFIED (predicted ≥ 71 bp; slope ≤ 0) |
| V11 | H009 primary: slope ranks 51–200 (reversal) | −144.9 (t −2.62) | −54.3 (t −1.35; winsorized t −1.86); 2023 −117 (t −2.9), 2024 +9 | Size criterion met, t criterion NOT met → INCONCLUSIVE |
| V12 | H009 secondary: winner-decile demeaned 7d return | −159.7 (t −4.13) | **−109.1 (t −3.51)**; 2023 −114, 2024 −104; median-of-medians −278 | PASS |

Overall H009 status: INCONCLUSIVE by the registered rule (primary failed its t threshold); the effect
located by the registered secondary statistic (winner fade) replicated in both validation years.
Full-universe top-50 composite in validation: −38 bp (t −0.6) — no momentum among liquid coins.
Holdout remains unspent for the cross-sectional family.

## Event family — perp listing (run 2026-11-29, registration commit a494437; reproduced in 2 processes)

| # | Hypothesis | Discovery (94 ev.) | Validation (86 ev., 25 high run-up) | Verdict |
|---|-----------|--------------------|---------------------------------------|---------|
| V13 | H010 high-run-up CAR_mkt[+1,+30] | −26.5% (t −3.4) | −10.2% (t −1.39), median −16.3% | INCONCLUSIVE (size ok, t fails) |
| V13b | H010 secondary all-event CAR_mkt[+1,+30] < 0 | −10.4% | −6.75% (t −1.52) | pass |
| V14 | H010-S BTC-hedged 30d short, net (high run-up) | mean +19.4%, med +22.2%, hit 88% | **mean +19.2%, median +19.2%, hit 72%**, clustered t 2.62, worst −51%, best +92% | **PASS** |

Validation also: all 86 events, hedged short net mean +18.4%, median +21.6%, hit 81% (t 4.44);
run-up +36.6% (t 5.6) and announcement +15.5% (t 4.9) replicate strongly. Funding on shorts was
−2.0%/30d in validation (shorts paid on average) vs +4.0% in discovery.
Caveat: BTC-hedged P&L includes generic alt-vs-BTC underperformance in 2023–24; the listing-specific
(market-adjusted) component is −6.8% (all) / −10.2% (high run-up).

Holdout attempt 1 for H010/H010-S (2026-11-29T13:50Z) crashed before computing any statistic: zero
events loaded because perps first listed in 2025–26 have no file under data/processed (loader bug).
No holdout output was produced or viewed. Loader fixed (no change to statistics/thresholds;
discovery and validation outputs verified identical after the fix); single rerun follows.

## Holdout — H010 / H010-S (2026-11-29, attempt 2, code after commit fixing the loader)

| # | Hypothesis | Holdout (2025-01..2026-09 day 0) | Verdict |
|---|-----------|-----------------------------------|---------|
| HO6 | H010 / H010-S | 12 events total; **1** high-run-up event (FUNUSDT, CAR_mkt −9.6%, hedged short −53.6%) | INCONCLUSIVE — insufficient sample (< 10 high-run-up events, rule registered in advance) |

Descriptive (all 12 events): run-up +17.3% (t 2.9), announcement +16.9% (t 3.8), post CAR_mkt[+1,+30]
−6.5% (t −0.9, median −10.3%); BTC-hedged 30d short net mean +27.0%, median +33.0%, hit 83%; shorts
paid funding −8.1%/30d on average. Structural change: Binance now mostly lists perps at or before
spot listing, so the "constraint removal" event has nearly vanished — the opportunity set shrank
from ~45 events/yr (2020) to ~6/yr (2025–26).
Holdout status: spent for the perp-listing event family.

## H011 — multi-venue listing + placebo (run 2026-11-29, registration 5b53ed5; reproduced in 2 processes)

| # | Test | Discovery | Validation 2023–24 | Verdict |
|---|------|-----------|--------------------|---------|
| V15a | FIRST high run-up CAR_mkt[+1,+30] | −23.6% (t −3.02, n 35) | −10.4% (t −1.58, n 23), median −16.3% | NOT MET (size ok, t narrowly fails) |
| V15b | PLACEBO > FIRST-all, FIRST-all < 0 | +8.5% (n 6) vs −10.6% | **+1.9% (n 29, t 0.37) vs −5.7% (n 85, t −2.07)** | **PASS** |

Placebo coins had the same pre-listing run-up (+30.7%) and announcement pop (+18.0%) as FIRST coins
(+32.7%, +15.1%) but no post-listing decline. Venue split (validation): Binance-first −8.5% (t −1.85,
n 42), Bybit-first −3.0% (t −0.65, n 43). Tradable proxy (spot-based, no funding): high run-up
median +20.0%, hit 83%, mean +1.8% (tail squeezes dominate the mean).
Overall H011: mechanism confirmed (V15b); effect-size test inconclusive (V15a).

## H012-S — squeeze-hedged pair (run 2026-11-29; registration recorded confound + predicted failure)

| # | Test | Discovery | Validation 2023–24 | Verdict |
|---|------|-----------|--------------------|---------|
| V16 | HIGH / pair stop 40% | mean +42.5% (t 2.6), median +29.0%, worst −46.8% | mean +4.5% (t 0.59), median +13.1%, hit 74%, worst −65.3% | FAIL (t and worst-event criteria not met; not falsified, mean > 0) — as predicted |

Leg decomposition (no stop): discovery short +3.7% / basket +37.0%; validation short +5.5% / basket +3.8%.
Hedge effectiveness when basket drift is absent: pair std 0.36 vs naked 0.52; worst no-stop −134% vs −185%.

## H013 — impact decomposition by vol regime (run 2026-11-29, registration 5c33417)

| # | Test | Discovery 2018–22 | Validation 2023–24 | Verdict |
|---|------|-------------------|--------------------|---------|
| V17 | pooled τ(high) − τ(low) | −0.007 (t −0.57); BTC +0.003, ETH −0.016 | **−0.022 (t −1.74)**; BTC −0.005, ETH −0.038 (t −1.91) | **FALSIFIED** (Δτ ≤ 0) |

τ ≈ 0.35–0.46 in both regimes (≈ 40% of 1-minute impact reverses within 30 min). Impact per unit of
standardized flow is ~1.7–2× larger on high-vol days, but the temporary share does not rise — it falls
slightly in validation. Minute-scale liquidity provision does not explain H003.

## H015 — volatility feedback (run 2026-11-29, registration commit before E029 output)

| # | Test | Discovery 2018–22 | Validation 2023–24 | Verdict |
|---|------|-------------------|--------------------|---------|
| V18 | b_v (y4 on vol shock, controlling u, u×hv) | +0.013 (t 0.82); up +0.014, down +0.013 | **+0.043 (t 2.25)**; up +0.023, down +0.031; BTC t 1.54, ETH t 1.70 | PASS by registered rule (tentative: discovery t < 1) |

Key side result: H003's u×high-vol term stays significant controlling for the vol shock (discovery t −6.1,
validation t −3.0) → volatility feedback is a separate, small premium and does not explain H003.

## H016 — funding crowding in tail perps (ranks 41–150) (run 2026-11-29)

| # | Test | Discovery | Validation 2023–24 | Verdict |
|---|------|-----------|--------------------|---------|
| V19 | Q1−Q5 3d price spread | +61.3 bp (t 2.72) | +4.9 bp (t 0.39); 1d −5.5 bp | NOT REPLICATED (fails bar; not falsified since > 0) |
| V20 | E009 tail net SR (base) | 1.07 | −0.64 (opt 0.26, pess −2.55); 2023 −1.51, 2024 +0.03 | FAIL |

## Long-horizon family (run 2026-11-30, registration cfd970e)

| # | Hypothesis | Discovery | Validation 2023–24 | Verdict |
|---|-----------|-----------|--------------------|---------|
| V21 | H017 long/flat trend α vs vol-matched long | α +6.8%/yr (t 1.37), DD −11% vs −47% | α −5.4%/yr (t −1.13), DD −14.7% vs −22.2% | INCONCLUSIVE (DD criterion met, α not) |
| V22 | H018 3–12m XS slope (sign −) | −5.7% (t −2.43) | **−5.5% (t −2.13)**; residual −5.3% (t −2.26) | **REPLICATED** |

H018 economics: winners-minus-losers simple-return spread net +0.3%/mo (disc.) vs −5.1%/mo (val., t −1.22).
| HO7 | H018 / H018-S holdout (2025-01..2026-10, 21 months, ~90 coins) | — | slope +0.5% (t 0.15); residual −0.8% (t −0.29); losers−winners net +0.1%/mo, SR −0.03 | **FALSIFIED** (slope ≥ 0); H018-S fails |

Holdout status: now spent for the long-horizon cross-sectional family (caveat recorded at registration).

## H020 — dead or dormant (run 2026-11-30, registration 14ba73f)

| # | Effect | Disc. ON / OFF | Val. ON / OFF (127 ON days) | Criterion |
|---|--------|----------------|-----------------------------|-----------|
| V23a | H007 | +375 (t 3.5) / +175 (t 1.8) bp/7d | **+455 (t 2.75) / −67 (t −1.6)**, diff t 3.29 | PASS |
| V23b | H004 | +214 (t 3.9) / +8 bp/3d | −68 (t −1.16) / +12 | FAIL |
| V23c | H002 | 0.134 (t 3.4) / 0.050 | −0.077 (t −1.19) / **+0.115 (t 3.46)** | FAIL |
| V23d | H016 (secondary) | +210 (t 3.8) / ≈0 | **+113 (t 3.19) / −18**, diff t 3.61 | (secondary) pass |

Overall H020: INCONCLUSIVE (1 of 3 core effects; not falsified). Effect-level: H007 and H016 dormant (regime-
conditional); H004 dead; H002 regime dependence reversed.

## H021 — regime-gated strategies, holdout (2026-11-30)
| # | Hypothesis | Holdout 2025-01..2026-10 | Verdict |
|---|-----------|---------------------------|---------|
| HO8 | H021a / H021b | **0 regime-ON days of 669** (median LEV 3.3%/yr) — gated books would be flat throughout | INCONCLUSIVE (< 60 ON days, rule registered in advance) |
Only the regime series (funding of the original 87 perps) was read from the holdout for this test.

## H014b — reconstructed taker orders (run 2026-11-30; all 48 asset-months present, 0% excluded)
| # | Test | Discovery | Validation 2023–24 | Verdict |
|---|------|-----------|--------------------|---------|
| V24 | π_large − π_small (sign +) | +0.19 (t 1.65) | **+0.336 (t 7.53)**, median +0.37, 96% of months > 0; BTC +0.27, ETH +0.40; π small 0.48 / mid 0.51 / large 0.82 | **REPLICATED** |

## H022 — avoid non-shortable tail winners (run 2026-11-30, registration ad4158f, integrity amendment logged)
| # | Test | Discovery 2019-06..2022 | Validation 2023–24 | Verdict |
|---|------|-------------------------|--------------------|---------|
| V25 | weekly filtered − baseline, net | +2.5 bp (t 0.29) | +2.3 bp (t 0.82), 57% weeks > 0; ≈ +1.2%/yr | INCONCLUSIVE (> 0 but t < 1.65); economically trivial |
Excluded share ≈ 7% (disc.) / 3% (val.) of the basket; excluded coins' simple weekly return +114 / +91 bp
vs basket +218 / +115 bp.

## Unlock family (run 2026-11-30; registrations db76f49 (H023) and the H024 commit before validation)

| # | Test | Discovery | Validation 2023–24 | Verdict |
|---|------|-----------|--------------------|---------|
| V26 | H023 SELLER CAR[−30,+5] | −0.4% (t −0.11, n 109) | −3.1% (t −1.49, n 139), median −4.6%; OTHER −1.8% | INCONCLUSIVE (t fails) |
| V27 | H024 pooled CAR[−5,+5] | −3.0% (t −2.38, n 179) | **−1.82% (t −1.652, n 194)**, median −2.5% | PASS (marginal) |
| V27b | H024 secondary: non-shortable < shortable | −4.9% vs −0.5% | +0.5% (n 29) vs −2.2% (n 165) | reversed |
| HO9 | H024 pooled CAR[−5,+5], holdout 2025-01..2026-09 | — | **−2.07% (t −1.82, n 202)**, median −3.2%, 64% < 0; 2025 −2.6%, 2026 −1.2%; SELLER −1.3% (n 169), OTHER −6.0% (n 35) | **REPLICATED (holdout)** |
(The holdout_access.log line reads "H023 final holdout test" because H023/H024 share E038; it is this single run.)
Holdout status: spent for the unlock family.
| V28 | H030 CAR(d0+2,d0+62) new spot listings, validation 2023-01..2024-10 | ≤ −1% & t ≤ −1.65 | **−15.4% (t −3.47, n 100)**, median −23.5%; simple excess −8.5% (t −1.28), median −24.0%, 79% below market; no perp −21.2% simple (t −5.66, n 39); with perp −0.4% simple (median −24.7%, n 61; right-tail winners) | **PASS** → holdout |
| HO10 | H030 CAR(d0+2,d0+62) new spot listings, holdout 2025-01..2026-08 | ≤ −1% & t ≤ −1.65 | **−32.7% (t −7.19, n 117)**, median −35.8%; simple excess −21.9% (t −6.81), 82% below market; with perp −20.6% simple (t −6.16, n 106); perp short vs market net +11.6%/trade (median +21.8%, hit 73%, worst −225%, top-5 share 26%; shorts paid 8.7% funding on average) | **REPLICATED (holdout)** |
(Attempt 1 crashed before any statistic: `xs_panel` did not load symbols first listed in 2025–26; fixed with the opt-in `hold_only_symbols` flag and rerun once. Both attempts are in holdout_access.log.)
Holdout status: spent for the new-listing family.
| V29 | H032 perp-only listings CAR(d0+2,d0+62), validation 2023-01..2024-10 | mean < 0 & t ≤ −1.65 | **−26.2% (t −2.76, n 20)**, median −34.0%; simple −35.4% (t −2.84); 80% below market; perp short net +40.2% (t 3.02), hit 80%, worst −88%, funding received +5.1% | **PASS** → holdout |
| HO11 | H032 perp-only listings CAR(d0+2,d0+62), holdout 2025-01..2026-08 | mean < 0 & t ≤ −1.65 | **−18.5% (t −2.11, n 196)**, median −22.8%, 70% below market; **simple excess +7.4% (t 0.52)**; perp short net −10.7% (median +21.9%, hit 68%), worst −2,977% (MYX ×29 + 139% funding), M −852%; ex-MYX mean +8.9%; shorts paid 3.0% funding on average | **REPLICATED (log, holdout)**; economics negative untrimmed |
Holdout status: spent for the perp-only listing population.
| HO12 | H036 US-stock perp weekend → Monday-session reversal, single final test, 32 weekends 2026-01..10, 129 perps, 1,935 obs | slope < 0 & t ≤ −1.65 | pooled slope −0.025 (weekend-clustered t −0.31); cross-sectional −0.026 (t −0.36); market component −0.35 (t −1.21, n 32); fade book −14.8 bp/weekend (hit 38%); mean |W| 177 bp | **NOT SUPPORTED** (slope < 0 but far from threshold) |
(Attempt 1 crashed in result formatting before any statistic was printed; fixed and rerun once. Both attempts logged.)
| V30 | H041 coin-age factor (FM slope on age rank), validation 2023-01..2024-12 | t ≥ 1.65 | **+3.92%/month (t 1.79, 24 months)**; > 120 days +3.49% (t 1.61); oldest − youngest quintile +3.07% (t 1.98), net Sharpe 1.03; 2023 +3.1, 2024 +4.7 | **PASS** → holdout |
| HO13 | H041 coin-age factor, holdout 2025-01..2026-09 | t ≥ 1.65 | **+7.72%/month (t 3.72, 21 months)**; > 120 days +8.17% (t 3.91; outside every window read by H030); oldest − youngest quintile +6.85% (t 3.95), net +6.70%, Sharpe 3.1; 2025 +10.4, 2026 +4.2 | **REPLICATED (holdout)** |
Survivorship check (validation data only): coin-months dropped for < 80% coverage are 7/966 oldest (partial −41.6%), 0/940 youngest; including them lowers the oldest quintile ≈ 0.3%/month (spread ≈ +2.8% instead of +3.1%). Holdout status: spent for the age factor.
| V31 | H046 BTC variance risk premium → next-week BTC return, validation 2023-07..2024-12 (77 weeks; no discovery period exists) | slope > 0 & t ≥ 1.65 | slope 0.054 (NW t 0.71, R² 0.007); BVOL² alone −0.007 (t −0.11); RV −0.035 (t −0.67); 30-day daily +0.25 (t 1.03); timing book SR 1.11 vs buy-and-hold 1.55 | **NOT SUPPORTED** (holdout not run) |
| V32 | H047 BTC turn-of-month, validation 2023-01..2024-12 | TOM − other > 0 & t ≥ 1.65 | **TOM −31.2 bp/day vs +32.0 (t −2.54)**; ETH −39.8 vs +22.2 (t −2.17); top-200 −40.0 vs +12.5 (t −1.38); TOM-only BTC −16.2%/yr | **FALSIFIED** (sign reversed) |
| V33 | H048 IVOL factor, validation 2023-01..2024-12 | slope < 0 & t ≤ −1.65 | **−6.59%/month (t −3.40)**; MAX −3.97% (t −2.35); joint with age: IVOL −6.08% (t −2.99), age +2.32% (t 0.97) | **PASS** → holdout |
| HO14 | H048 IVOL factor, holdout 2025-01..2026-09 | slope < 0 & t ≤ −1.65 | **−11.12%/month (t −6.12, 21 months)**; MAX −10.16% (t −7.08); joint with age: IVOL −10.22% (t −4.67), age +4.52% (t 1.66); MAX-joint age +5.85% (t 2.48) | **REPLICATED (holdout)** |
Holdout status: spent for the IVOL/MAX family.

## Lottery/funding follow-ups and amendment A2 (run 2026-12-01)
| # | Test | Criterion | Result | Verdict |
|---|------|-----------|--------|---------|
| D-H049 | Hourly realized skewness, discovery 2019-07..2022-12 | t ≤ −2.0 | −3.26%/month (t −1.49); joint with IVOL +1.25% (t 0.47) | REJECTED at discovery |
| D-H050 | 30-day funding level, discovery 2020-03..2022-12 | t ≤ −2.0 | −1.33%/month (t −0.80); carry book net +0.92% (SR 0.15) | REJECTED at discovery |
| V34 | H051 IVOL slope non-shortable − shortable, validation 2023–24 | diff < 0 & t ≤ −1.65 | +1.02% (t 0.27); shortable IVOL −4.44% (t −3.99) | NOT CONFIRMED |
| A2 | Age / IVOL / composite quintile books in simple returns, top-200 (disc. / val.) | descriptive | age +0.77% (SR 0.15) / +1.13% (SR 0.26); IVOL −1.39% (SR −0.25) / +3.50% (SR 0.80); composite +1.90% (SR 0.35) / +2.28% (SR 0.46) | Economic claims of F031–F033 withdrawn (F034) |
No holdout file was read for any of these.
| D-H052 | Long-only composite tilt vs EW universe, simple, net, discovery | mean > 0 & t ≥ 2.0 | +1.07%/month (t 0.88); inverse-vol L/S +2.18% (t 0.96) | REJECTED at discovery |
(A2 rerun after the redenomination fix: books unchanged; see REGISTRY A2.)
| D-H053 | Composite simple-return book in OFF-regime months, discovery 2020-02..2022-12 | mean > 0 & t ≥ 2.0 | −0.14%/month (t −0.05, 22 months) | REJECTED at discovery |
| V35 | H054 BTC short-variance premium, validation (d 2023-07..2024-11) | mean > 0 & NW t ≥ 1.65 | **VRP 0.080 (t 3.42)**, +8.4 vol points, 76% of days positive; monthly SR 1.92, worst −0.216 | **PASS** → holdout |
| HO15 | H054 BTC short-variance premium, holdout (d 2025-01..2026-09) | mean > 0 & NW t ≥ 1.65 | VRP +0.036 (**t 1.47**), +5.5 vol points, 72% of days positive; monthly SR 0.74, worst −0.419 | **NOT REPLICATED** (positive, below threshold) |
Holdout status: spent for the BVOL family (H046 never reached it; H054 is the single run).
| D-H055 | Pre-FOMC 24h BTC drift vs control, discovery (42 statements) | diff > 0 & t ≥ 2.0 | +106 bp (t 1.76); ETH t 1.85; top-50 t 2.13 | REJECTED at discovery |
| V36 | H055b (post-hoc) pre-FOMC top-50 EW drift, validation (16) | diff > 0 & t ≥ 1.65 | **−40 bp (t −0.54)**, 25% positive; BTC −10 bp | **FALSIFIED** (holdout not run) |
| D-H056 | BTC 30-day OI growth → next 30-day return, discovery 2020-10..2022-12 | slope < 0 & t ≤ −2.0 | −0.167 (t −1.21); ETH +0.466 (t 1.82) | REJECTED at discovery |
| V37 | H057 intraday periodicity (top-50, k = 1..20), validation 2023–24 | slope > 0 & t ≥ 1.65 | +0.42 bp/hour (t 0.89); k = 2..20 t 1.94; decile +0.24 bp | **NOT REPLICATED** (discovery t 4.22) |
| D-H059 | Listing-short capacity from bookDepth (58 validation events) | design study: capacity = largest Q with ≥ 90% feasible and slippage ≤ 100 bp | bid depth 1% median $321k; $100k → 34 bp; $250k → 84 bp | capacity **$250k/event**; edge, not liquidity, binds |
| V38 | H058 book-depth imbalance (±1%) → next-hour perp return, BTC/ETH, validation 2023–24 (no discovery period) | both slopes > 0 & mean t ≥ 2.0 | BTC +0.73 bp (t 1.76), ETH +0.54 bp (t 1.08); mean t 1.42; vanishes with lagged-return control; net −114%/−141% per yr | **NOT PASSED** (holdout not run) |
| D-H060 | Coin-margined vs USDT-margined funding gap, dynamic pair book, discovery 2022-07..12 (48 coins) | net > 0 & t ≥ 2.0 | −0.63 bp/week (t −0.37); gross +6.6, flips cost ≈ 6.4 | REJECTED at discovery |
| V39 | H060b (post-hoc) static long-UM/short-CM pair, validation 2023–24 | mean > 0 & t ≥ 1.65 | +17.8 bp/week (t 1.12); funding part +2.0 bp, basis noise +16.0; worst −424 bp | **NOT REPLICATED** |
| D-H061 | Stablecoin 7-day net issuance → next-week BTC return, discovery 2018–22 (260 weeks) | slope > 0 & t ≥ 2.0 | −0.019 (t −1.86); USDT-only t −1.22; no year positive & significant | REJECTED at discovery (wrong sign) |
| D-H062 | Option-cost study for the BTC variance premium (EOHSummary 2023-05..10, 109 days) | design: costs ≥ 4.2 vol pts → 'absorbed' | half-spread 0.50 + fee 0.27 + hedging 0.80 = **1.63 vol pts** | premium survives costs; → P011 |
| V40 | H063 ETH variance premium (ETHBVOL² − forward RV), validation 2023-07..2024-11 (514 days) | mean > 0 & t ≥ 1.65 | 0.058 (t 2.19), +6.0 vol pts, 66.5% positive; month-start Sharpe 1.03, worst −0.451 | **PASS** → P012 (holdout spent for the family) |
| D-H064 | Alt-season persistence (top-50 EW alts vs BTC, 28d → next 28d), discovery 2019-07..2022-11 | slope > 0 & t ≥ 2.0 | +0.033 (t 0.34); only 2019 positive (t 3.7) | REJECTED at discovery |
| D-H065 | Perp/spot volume ratio → next-month excess return, discovery 2020-07..2022-12 | slope < 0 & t ≤ −2.0 | −2.05% (t −1.12); −1.02% (t −0.37) with IVOL and age | REJECTED at discovery |
| D-H066 | Round-number crossings continue (Osler stop-loss cascades), BTC/ETH 1h, discovery 2018–22 | coef > 0 & t ≥ 2.0 | **−5.64 bp (t −3.44)**, every year negative | REJECTED (opposite sign) |
| V41 | H066b (post-hoc) round-number crossings reverse, validation 2023–24 | coef < 0 & t ≤ −1.65 | −1.67 bp (t −1.37); 2023 t −3.3, 2024 +0.9; fade net −7 bp | **NOT REPLICATED** |
| V42 | H067 leverage (7-day funding) → forward variance premium, BTC & ETH, validation 2023-07..2024-11 | both slopes < 0 & mean t ≤ −1.65 | BTC +0.099 (t 0.60), ETH +0.010 (t 0.06); premium highest after high funding | **FALSIFIED** |
| D-H068 | Same-calendar-month seasonality (top-200), discovery 2019-07..2022-12 | slope > 0 & t ≥ 2.0 | −0.78% (t −0.47); lag-12 −1.72% (t −1.07) | REJECTED at discovery |
| D-H069 | Entry funding → listing-short outcome (P007 design), 82 events 2020–24 pooled | slope > 0, ρ > 0, t ≥ 2.0 | +0.037 (t 0.60), ρ 0.14; worst event had positive funding | NOT SUPPORTED |
| D-H070 | Unlock-short capacity from bookDepth (160 validation events) | design: largest Q with ≥ 90% feasible and slippage ≤ 50 bp | bid depth 1% median $698k; $100k → 25 bp; $250k → 57 bp | capacity **$100k/event** |
| D-H071 | USDT premium over USDC (USDCUSDT z-score) → next-7-day BTC, discovery 2019–22 | slope > 0 & t ≥ 2.0 | +37.6 bp/s.d. (t 0.97); raw level t −2.05 | REJECTED at discovery |
| D-H072 | BTC return outside minus inside US hours, discovery 2018–22 | diff > 0 & t ≥ 2.0 | +0.72 bp/hour (t 0.64); ETH t 0.74 | REJECTED at discovery |
| D-H073 | CME weekend gap (Fri 22:00 → Sun 23:00 UTC) → CME-week BTC return, discovery 2018–22 (258 weeks) | slope < 0 & t ≤ −2.0 | +0.13 (t 0.61); fill rate 74% vs placebo 60%, both at/below random-walk fill odds; fade mean −0.75%, hit 68% | REJECTED at discovery |
| D-H074 | 52-week-high nearness (PH) → next-month abnormal return, top-200, discovery 2020–22 (36 months ≥ 20 coins) | slope > 0 & t ≥ 2.0 | +1.26%/mo (t 0.59); joint with past return/IVOL/age +5.35% (t 2.03) | REJECTED at discovery |
| D-H075 | Relative downside beta (β− − β, 180d) → next-month abnormal return, discovery 2019-06..2022-12 | slope > 0 & t ≥ 2.0 | −1.05%/mo (t −0.40); joint t 0.00 | REJECTED at discovery |
| V43 | H074b (post-hoc) PH conditional on past 12m return, IVOL, log age, validation 2023–24 (24 months) | slope > 0 & t ≥ 1.65 | +0.33%/mo (t 0.13); PH alone −0.98% (t −0.40); residual-PH book +1.4%/mo (t 0.60) | **NOT REPLICATED** |
| D-H076 | Weekly cross-sectional reversal (top-100), discovery 2019–22 (207 weeks) | slope < 0 & t ≤ −2.0 | −9.2 bp (t −0.16); reversal book −1.40%/wk simple (t −2.25) | REJECTED at discovery |
| D-H077 | Past return × abnormal volume interaction, discovery 2019–22 | interaction > 0 & t ≥ 2.0 | −249 bp (t −1.49): high-volume moves reverse more | REJECTED at discovery (wrong sign) |
| D-H078 | Hourly pump events (r > 15%, volume > 10× median) → CAR h+2..h+73 vs BTC, discovery 2018–22 (1,871 events) | mean < 0 & t ≤ −2.0 | −8.02% (t −5.16); no perp −8.08%, with perp −7.76% | **PASS** |
| V44 | H078 pump reversal, validation 2023–24 (1,000 events) | mean < 0 & t ≤ −1.65 | −8.23% (t −9.90); both years ≈ −8.2% | **PASS** |
| V45 | H078-S BTC-hedged perp short after pumps (perp prices + funding), validation 2023–24 (338 trades) | mean > 0 & monthly NW t ≥ 2.0 | +2.38%/trade, monthly t 1.89; funding −1.05%/trade; worst −146% | **FAIL** (design gate) → no holdout; prospective P013 |
| HO16 | H078 pump reversal, holdout 2025-01..2026-10 (1,263 events) | mean < 0 & t ≤ −1.65 | **−11.39% (t −10.93)**; 2025 −10.1%, 2026 −12.5% | **PASS → REPLICATED** |
| D-H079 | Hourly crash (r < −15%, volume > 10×) → rebound h+2..h+73, discovery 2018–22 (435 events) | mean > 0 & t ≥ 2.0 | −10.07% (t −2.42): continuation | REJECTED (wrong sign) |
| D-H080 | Perp-over-spot basis deviation → spot bar h+2 (skip one), discovery 2020–22 | slope > 0 & t ≥ 2.0 | −0.35 bp (t −1.10); unskipped +9.8 bp (t 25.8) | REJECTED |
| D-H081 | Pump events → CAR days 4–30, discovery 2018–22 (1,194 first-in-30d) | mean < 0 & t ≤ −2.0 | −0.27% (t −0.25); median −3.9% | REJECTED |
| V46 | H079b (post-hoc) crash continuation h+2..h+73, validation 2023–24 (305 events) | mean < 0 & t ≤ −1.65 | −9.15% (t −9.14) | **PASS** |
| V47 | H079b-S BTC-hedged perp short after crashes, validation 2023–24 (158 trades) | mean > 0 & monthly t ≥ 2.0 | +3.55%/trade, monthly t 4.45; worst −80% | **PASS** (design gate) |
| HO17 | H079b crash continuation, holdout 2025-01..2026-10 (829 events) | mean < 0 & t ≤ −1.65 | event mean **+2.62%**, daily-mean t −4.29; 290 events on 2025-10-10 rebounded +19.3% | **FAIL → NOT REPLICATED** |
| HO18 | H079b-S perp short after crashes, holdout (697 trades) | mean > 0 & monthly t ≥ 1.65 | **−11.19%/trade**, monthly t −1.80; worst −674%; funding −1.65%/trade | **FAIL** |
| D-H082 | Stealth volume (volume > 10×, |r| < 2%) → CAR h+2..h+73, discovery 2018–22 (8,262 events) | mean > 0 & t ≥ 2.0 | −0.94% (t −2.99); simple −0.47% (t −0.59) | REJECTED (wrong sign) |
| D-H083 | Quiet jumps (r > 15%, volume < 3×) reverse less than pumps, discovery 2018–22 (30 events) | diff > 0 & Welch t ≥ 2.0 | +4.28 pts (t 1.15) | NOT SUPPORTED (underpowered) |
| D-H084 | DefiLlama TVL growth (30d) → next-month abnormal return, discovery 2021–22 (20 months) | slope > 0 & t ≥ 2.0 | +1.45%/mo (t 0.34) | REJECTED at discovery |
| D-H085/H086 | Fee growth; fees-to-price vs own history, discovery 2021–22 | slope > 0 & t ≥ 2.0 | coverage 10 / 8.5 coins per month (< 15) | NOT TESTABLE → validation-only H085v/H086v |
| V48 | H085v fee growth → next-month abnormal return, validation-only 2023–24 (23 months) | slope > 0 & t ≥ 2.0, ≥ 12 months | +3.80%/mo (t 0.89) | NOT SUPPORTED |
| V49 | H086v fees-to-price vs own history, validation-only 2023–24 (19 months) | slope > 0 & t ≥ 2.0, ≥ 12 months | +0.36%/mo (t 0.08) | NOT SUPPORTED |
| D-H087 | Average trade size (retail clientele), joint with volume → next month, discovery 2019–22 | slope > 0 & t ≥ 2.0 | +0.77%/mo (t 0.19) | REJECTED at discovery |
| D-H088 | Change in average trade size (retail surge) → next month, discovery 2019–22 | slope > 0 & t ≥ 2.0 | −1.88%/mo (t −1.01) | REJECTED (wrong sign) |
| D-H089 | Quarterly basis minus realized perp funding to expiry (term premium), BTC+ETH USD-M, expiries 2021–22 | mean > 0 & NW(90) t ≥ 2.0 | −1.10%/yr (t −0.74); basis 9.8% vs funding 10.3% | REJECTED at discovery |
| R-H090 | Pump reversal in coins > 365 days old (robustness of H078), discovery + validation | mean < 0; t ≤ −2.0 / ≤ −1.65 | −8.63% (t −3.92) / −8.30% (t −9.81) | **PASS** (not a listing artifact) |
| D-H091 | Combined monthly book of listing, unlock and pump shorts, validation 2023–24 (design) | combined Sharpe > best single and milder worst month | combined Sharpe −0.27 (pump alone 1.41); listing sleeve worst month −300% (ORDI −396%) | NOT DIVERSIFYING |
| D-H092 | Pump-short timing grid (delay 1/6/24 h × hold 24/72 h), discovery 2020–22 (322 trades) | selection: best monthly t with mean > 0 | all cells ≈ 0 or negative; selected delay 24 / hold 24 (+0.02%, t 0.50) | selection made |
| V50 | H092 selected pump short (delay 24 h, hold 24 h), validation 2023–24 (338 trades) | mean > 0 & monthly t ≥ 2.0 | +0.37%/trade, monthly t 1.24 | **FAIL** |
| D-H093 | Volume collapse (7-day volume < 15% of 180-day median) → CAR 30 days, discovery 2018–22 (31 events) | mean < 0 & t ≤ −2.0 | +0.36% (t 0.25); delisting within 90 days 3.2% vs placebo 3.4% | REJECTED at discovery |
| D-H094 | Coinbase premium z → next-7-day BTC, discovery 2018–22 | slope > 0 & t ≥ 2.0 | +63 bp/s.d. (t 1.94); 1-day t 2.43 | REJECTED (narrowly) |
| D-H095 | Weekend minus weekday alt−BTC spread (top-50), discovery 2019–22 | diff > 0 & t ≥ 2.0 | +22 bp/day (t 1.36); weekend trade −24 bp | REJECTED at discovery |
| V51 | H094b (post-hoc) Coinbase premium → next-day BTC, validation 2023–24 | slope > 0 & t ≥ 1.65 | +20.0 bp/s.d. (t 2.22); trade +32%/yr, Sharpe 1.02 | **PASS** |
| HO19 | H094b Coinbase premium → next-day BTC, holdout 2025-01..2026-10 | slope > 0 & t ≥ 1.65 | +4.9 bp/s.d. (t 0.62); trade +6.7%/yr, Sharpe 0.22 | **FAIL → closed** |
| D-H096 | Coinbase first trading day → Binance CAR +1..+30 vs BTC, discovery 2019–22 (90 events) | mean < 0 & t ≤ −2.0 | −10.60% (t −2.56); run-up +23.7%; perp short −0.8%/trade, worst −327% | **PASS** |
| V52 | H096 Coinbase-listing fade, validation 2023-01..2024-11 (15 events) | mean < 0 & t ≤ −1.65 | −25.33% (t −6.31); perp short +14.7%/trade (n 9) | **PASS** |
| HO20 | H096 Coinbase-listing fade, holdout 2025-01..2026-09 (28 events) | mean < 0 & t ≤ −1.65 | −13.85% (t −1.19), 79% negative; days +1..+5 −7.6% (t −5.9); perp short +1.0%, worst −189% | **FAIL → NOT REPLICATED** |
| D-H097 | Net exchange inflow (Coin Metrics, z vs 90d) → BTC 7-day return, discovery 2018–22 | BTC slope < 0 & t ≤ −2.0, ETH < 0 | BTC −28.6 bp/s.d. (t −0.88); ETH +3.0 bp (t 0.07) | REJECTED at discovery |
| D-H098 | On-chain MVRV (capital-gains overhang) → next-month cross-section, discovery 2019–22 (39 months, ~36 coins) | FM slope > 0 & t ≥ 2.0 | −0.99%/mo (t −0.79); joint with momentum/IVOL/age +0.03% (t 0.01) | REJECTED at discovery |
| D-H100 | Distance-method pairs trading, top-50, 10 pairs, 2σ open, 90-day window, discovery (39 portfolios 2019-07..2022-09) | gross > 0 & t ≥ 2.0 | −1.76%/mo (t −0.68); net −1.94%; worst month −87% (MATIC/BNB shorts, 2020-12 portfolio −217%) | REJECTED at discovery |
| D-H101 | Market-wide crash hour (top-100 basket ≤ −4%/h) → basket CAR h+2..h+73, discovery 2018–22 (96 events) | mean > 0 & t ≥ 2.0 | −0.34% (t −0.23); median +2.0%; worst −56% (LUNA) | REJECTED at discovery |
| D-H099 | Upbit KRW first trading day → Binance CAR +1..+30 vs BTC, discovery 2018–22 (18 events) | mean < 0 & t ≤ −2.0 | +2.39% (t +1.03); day 0 +17.8%; days +1..+5 −8.6% (t −6.6) | REJECTED at discovery → H099b (post-hoc, +1..+5) |
| V53 | H099b (post-hoc) Upbit listing days +1..+5 vs BTC, validation 2023-01..2024-11 (18 events) | mean < 0 & t ≤ −2.0 | −6.64% (t −3.39); 5-day perp short +4.9%/trade (t 1.6, worst −36%) | **PASS** |
| HO21 | H099b Upbit listing days +1..+5 vs BTC, holdout 2025-01..2026-09 (46 events) | mean < 0 & t ≤ −1.65 | −10.87% (t −7.18), 80% negative; 5-day perp short +5.55%/trade (t 3.25, worst −20%) | **PASS → REPLICATED** |
| D-H103 | Wikipedia abnormal pageviews → next-month cross-section, discovery 2019–22 | FM slope < 0 & t ≤ −2.0 (≥ 6 months with ≥ 15 coins) | 0 qualifying months (median 4.5 coins): current-title pageviews start 2021–24 for most coins | NOT TESTABLE (coverage) |
| D-H104 | Bithumb KRW listing (Upbit-overlap excluded) → days +1..+5 vs BTC, discovery 2018–22 (44 events) | mean < 0 & t ≤ −2.0 | −2.22% (t −1.09); listing day only +2.1% | REJECTED at discovery |
| R-H105 | Capacity of the Upbit 5-day short (P016) from bookDepth, validation 2023–24 (18 events) | design (frozen: ≥ 90% feasible, mean slip ≤ 100 bp) | bid depth 1% median $519k; $250k → 51 bp; $500k → 108 bp | Capacity $250k/event |
| D-H106 | BTC 7-day funding (z vs 180d) → BTC 7-day return, discovery 2020-07..2022-12 | slope < 0 & t ≤ −2.0 | +12.8 bp/s.d. (t +0.22); market median t −0.06; alt basket t +2.26 (wrong sign) | REJECTED at discovery |
| R-H107 | Upbit listing: drift from listing hour +1 to the day-0 UTC close, discovery + validation (36 events) | design: mean < 0 & t ≤ −2.0 | −3.19% (t −3.19), 89% negative; L+1 → day 5 −10.8% vs −7.6% (daily entry) | PASS → P017 |
| D-H108 | Upbit warning designation → days +1..+5 vs BTC (rebound), discovery 2019–22 (15 events) | mean > 0 & t ≥ 2.0 | −0.34% (t −1.64); day 0 −5.1%; intraday T+1h → close −4.2% (t −6.6) | REJECTED at discovery → H108b (post-hoc intraday) |
| V54 | H108b Upbit warning intraday continuation, validation 2023-01..2024-11 | mean < 0 & t ≤ −2.0, ≥ 6 events | 3 events: −1.64%; short +1.3% | INCONCLUSIVE (too few) → prospective P018; holdout not read |
| D-H109 | Binance spot premium over multi-venue index (abnormal) → next-week cross-section, discovery 2020-07..2022-12 (128 weeks) | slope < 0 & t ≤ −2.0 | +14.3 bp (t +0.34); next-day +58 bp (t +2.5, opposite sign); median premium 2.7 bp | REJECTED at discovery |
| D-H110 | Causal EMD trend (512-day window, slow modes ≥ 120 days) vs H017 trend, top-50 long/flat, discovery 2019–22 | EMD − H017 > 0 & t ≥ 2.0 | −0.43%/mo (t −1.20); causal EMD Sharpe 0.35 vs H017 0.77; non-causal EMD Sharpe 1.24 (leakage +1.96%/mo, t 3.83) | REJECTED at discovery |
| D-H111 | Binance spot delisting announcement → days +1..+5 vs BTC, discovery 2017–22 | mean < 0 & t ≤ −2.0, ≥ 10 events | 4 events, 1 announcement (−14.3%) | INCONCLUSIVE (too few) → H111v validation-only |
| V55 | H111v Binance delisting announcement → days +1..+5 vs BTC, validation 2023-01..2024-11 (36 coins, 12 announcements) | mean < 0 & t ≤ −2.0 | −12.41% (t −3.13); announcement hour −38%; perp short (12) +2.9%, worst −46% | **PASS** |
| HO22 | H111v Binance delisting announcement → days +1..+5 vs BTC, holdout 2025-01..2026-09 (81 coins, 16 announcements) | mean < 0 & t ≤ −1.65 | −24.12% (t −4.26); to removal −72%; perp short (54) mean +1.6%, median +14.6%, worst −328% | **PASS → REPLICATED** (statistical; short not viable) |
| V56 | H112 Binance monitoring tag → days +1..+5 vs BTC, validation 2023-10..2024-10 (34 coins, 5 notices) | mean < 0 & NW t ≤ −2.0 over notice days | −12.2% (91% negative; all 5 notices negative) but t not computable from 5 notices | INCONCLUSIVE → P020; holdout not read |
| D-H113 | Binance USDT-perp delisting (spot kept) → days +1..+5 vs BTC, discovery 2022 (13 coins, 9 notices) | notice mean > 0 & t ≥ 2.0, ≥ 8 notices | −5.50% (t −1.42), 85% negative; notice hour +14.4% (t 1.0) | REJECTED at discovery |
| D-H114 | Launchpool vs other new listings, CAR(2..62), discovery 2020-09..2022-10 (20 vs 185) | diff < 0 & Welch t ≤ −2.0 | −5.68 pts (t −0.56) | REJECTED at discovery |
| D-H115 | Hacked-protocol token → days +2..+30 vs BTC, discovery 2018–22 | mean < 0 & t ≤ −2.0, ≥ 10 events | 8 events: −3.06% (t −1.06); days +2..+5 −11.7% | INCONCLUSIVE (too few) → H115v validation-only |
| V57 | H115v hacked-protocol token → days +2..+30 vs BTC, validation 2023-01..2024-11 (16 events) | mean < 0 & t ≤ −2.0 | −7.53% (t −1.67); large hacks −22% (descriptive) | FAIL; holdout not read → P021 (large hacks, prospective) |
| V58 | H116 funding-interval switch → crowded side loses (72 h), validation-only 2023-01..2024-11 | mean > 0 & t ≥ 2.0, ≥ 20 events | 16 events: −10.4% (t −2.28, wrong sign: squeezes continue) | INCONCLUSIVE (too few); holdout not read |
| D-H117 | Upbit KRW market (≥ 30 days) vs other top-200 coins, next-month return, discovery 2019–22 (43 months) | diff < 0 & t ≤ −2.0 | +1.76%/mo (t +1.54, wrong sign); −0.83% (t −0.38) with age/IVOL controls | REJECTED at discovery |
