# RESEARCH_STATE — authoritative continuity document

Last updated: 2026-12-01 (session 5). Earlier conclusions are preserved in `research/findings/FINDINGS.md` and
the registry; this file is the current snapshot.

## 1. Current research questions
1. **What survives statistically is tied to coin age, volatility and new supply — but mostly in log returns.**
   Replicated through the holdout: coin-age factor (F031), IVOL lottery effect (F033), new-listing fade (F028; perp-only
   F029), unlock-window dip (F025). **Correction (A2, F034):** in simple returns the equal-weight age / IVOL / composite
   books earn only +1–3.5%/month with t < 1.8 and Sharpe 0.15–0.9 (2019–24); medians are positive but rare explosive
   short-leg months erase most of the mean. Much of the effect is volatility drag on the typical coin. Slow
   characteristics (beta, price level, illiquidity, vesting, funding level, skewness, crowd positioning) and clock-timed
   flows show nothing (F026, F027, F030, H036–H040, H049, H050).
2. **The barrier is the short side's tail.** Listing and unlock shorts win 60–80% of the time, but rare explosive
   winners (MYX ×29) and crowded-short funding make concentrated shorts ruinous; a 50% stop does not fix it (H031).
   Open: capped-loss designs (options are not in public Binance data), diversification rules, and whether the age
   book's short leg carries the same tail.
3. Forward evidence: P005 (leverage regime), P006 (unlocks), P007 (new-listing short), P008 (age book) run daily.
4. Older open items: H003 mechanism (volatility feedback vs liquidity absorption); cross-exchange replication.

## 2. Phase
Phase IV (event and characteristic families, prospective tracking). Examined: hourly momentum/reversal/vol-regime,
funding (cross-section, carry, settlement timing), OI/liquidations/positioning, cross-sectional momentum, beta,
volatility management, price level, illiquidity, age, listings (spot, perp-only, anniversaries), unlocks
(window, rebound, vesting factor), expiries, stock-perp weekends, order flow (aggTrades, BTC/ETH).
Added 2026-12-01: perp order-book depth (bookDepth), coin-margined funding, stablecoin supply (DefiLlama). Not yet:
option quotes beyond 2023-05..10, cross-exchange prices, on-chain flows.

## 3. Status of every registered hypothesis
| ID | Short name | Discovery | Validation 2023–24 | Holdout 2025–26 | Status |
|----|-----------|-----------|--------------------|-----------------|--------|
| H001 | 24h echo reversal | z 5.3 | pass | **fail** | Failed in holdout |
| H002 | Hourly TSMOM (stat) | z 4.1 | pass | p 0.075 | Inconclusive |
| H002-S1 | TSMOM perp strategy | SR 1.07 | SR 1.09 | **SR −0.22** | Falsified |
| H003 | Vol-regime sign switch | z 4.8 | pass | **pass** | **REPLICATED** (small; not tradable alone) |
| H004 / -S | Funding X-section | t 2.7 / SR 1.79 | **fail** | — | Rejected |
| H005 | Liquidation overshoot | fail (BTC/ETH, 22 perps) | — | — | Rejected |
| H006 | Short-squeeze fade | 2 crash days | — | — | Rejected |
| C001-S | BTC/ETH cash-and-carry | 16.0%/yr | 10.3%/yr pass | 3.8%/yr (< 4% rf) | Inconclusive: premium ≈ risk-free now |
| H007 / -S | X-sectional momentum top-50 | t 3.3 / SR 1.50 | t 0.47 / SR 0.07 | — | Not replicated |
| H008 | Momentum in long tail | reversal instead | falsified | — | Falsified |
| **H009** | **Long-tail winner fade** | slope t −2.6; winner decile −160 bp/7d (t −4.1) | slope t −1.35 (fails t bar); **winner decile −109 bp (t −3.5)** | unspent | **Inconclusive by rule; effect replicated on registered secondary** |
| H009-S | Tail winner-fade short book (BTC hedge) | **SR −1.30, maxDD −99%** | — | — | Rejected at discovery gate |
| H010 | Perp listing → overpricing corrects (high run-up) | −26.5%/30d (t −3.4) | −10.2% (t −1.39) | 1 event | Inconclusive (t; then insufficient sample) |
| **H010-S** | **BTC-hedged 30d short of newly listed perp** | +19.4% mean, 88% hit | **+19.2% mean/median, 72% hit — PASS** | 1 event (−54%) | **Validated; holdout inconclusive (event population vanished)** |
| **H011** | **Multi-venue first-shortability + placebo** | FIRST −10.6% (t −2.1); placebo +8.5% (n 6) | **placebo +1.9% (n 29) vs FIRST −5.7% (t −2.1): mechanism PASS**; high run-up −10.4% (t −1.58) | spent (family) | **Mechanism confirmed; effect-size inconclusive** |
| H011-S | Tail-controlled first-shortability short | 24 configs, best mean R +0.07 (t 1.24) | — | — | Rejected at discovery (squeeze path risk) |
| H012-S | Squeeze-hedged pair (short event, long pumped basket) | +42.5%/ev (t 2.6) but = 2021 basket drift | +4.5% (t 0.59), worst −65% | — | Failed (predicted) |
| H013 | Temporary impact share rises in high vol (H003 mechanism) | Δτ −0.007 | Δτ −0.022 (t −1.74) | — | Falsified |
| H015 | Volatility feedback premium | b_v t 0.82 | b_v +0.043 (t 2.25), both signs | — | Replicated (tentative); does not explain H003 |
| H016 | Funding crowding in tail perps (41–150) | +61 bp/3d (t 2.7), SR 1.07 | +5 bp (t 0.4), SR −0.64 | — | Not replicated |
| H014 / H014b | Trade-size impact (reconstructed taker orders) | π large 0.79 vs small 0.60 (t 1.65) | **π 0.82 vs 0.48, gap +0.34 (t 7.5)** | — | **H014b REPLICATED** (large orders informed) |
| H017 | Long-horizon trend, top-50, monthly | SR 0.94 vs 0.74, DD −11% vs −47% | α −5.4% (bull mkt), DD −15% vs −22% | — | Inconclusive (crash insurance) |
| H022 | Avoid non-shortable tail winners (long-only) | +2.5 bp/wk (t 0.3) | +2.3 bp/wk (t 0.8) | — | Inconclusive; trivial size |
| H023 | Insider unlocks depress prices | −0.4% | −3.1% (t −1.49) | — | Inconclusive |
| **H024** | **Unlock-window dip (CAR −5..+5)** | −3.0% (t −2.4) | −1.8% (t −1.65) | **−2.1% (t −1.82)** | **REPLICATED (holdout)**; economics modest, tail-heavy → P006 |
| H025 | Funding-settlement flow (pre-settlement drift) | −1.6 bp (t −1.27), gate failed | not run | — | Not supported; post-hour relief +4 bp (t 2.9) below costs |
| H026 | Expiry-window (07–08 UTC, last Friday) reversal | +0.23 σ (t 1.15), gate failed | not run | — | Not supported; fade +31 bp descriptive, underpowered |
| H027 | Token-inflation factor (linear vesting) | −12 bp/mo (t −0.04), gate failed | not run | — | Not supported |
| H028 | Betting against beta (leverage split) | +2.0%/mo (t 1.29), gate failed | not run | — | Not supported; split reversed |
| H029 | Volatility-managed BTC/ETH/top-20 | α t 0.3 / 0.1 / −0.4, gate failed | not run | — | Not supported |
| **H030** | **New spot listings, days +2..+62** | −25.0% (t −6.0) | −15.4% (t −3.5) | **−32.7% (t −7.2)** | **REPLICATED (holdout)**; perp short +11.6%/trade net, tail-heavy → P007 |
| H031 | Stop-loss (50%) listing short | +10.2%/trade (t 1.98), worst −69%: gate failed | not run | — | Not supported (narrow) |
| H032 | Perp-only listings, days +2..+62 | n 2 (≤ 2022, descriptive) | −26.2% (t −2.8) | −18.5% (t −2.1) | Replicated (log); short loses in holdout (MYX ×29) |
| H033 | Retail long/short ratio contrarian (22 perps) | −29 bp/3d (t −0.81), gate failed | not run | — | Not supported |
| H034 | Nominal-price (unit bias) | −0.44%/mo (t −0.12), gate failed | not run | — | Not supported |
| H035 | Amihud illiquidity premium | +0.53%/mo (t 0.20), gate failed | not run | — | Not supported |
| H036 | US-stock perp weekend reversal (single test) | — | — | slope −0.025 (t −0.31) | Not supported |
| H037 | BTC leads small alts by 1h | −0.071 (t −2.7), wrong sign | not run | — | Not supported |
| H038 | Listing-day pump predicts the drift | −7.0% (t −0.49), gate failed | not run | — | Not supported; drift uniform across pump terciles |
| H039 | Post-unlock rebound (d0+6..+35) | −0.3% (t −0.15), gate failed | not run | — | Not supported; the unlock dip is permanent |
| H040 | Listing-anniversary (12-month cliff) dip | −0.9% (t −0.62), gate failed | not run | — | Not supported; 6-month window = continuing drift |
| **H041** | **Coin-age factor (young underperform)** | +6.2%/mo (t 3.8) | +3.9%/mo (t 1.8) | **+7.7%/mo (t 3.7)** | **REPLICATED (holdout)** in log returns; simple-return book SR 0.15 / 0.26 (A2, F034) → P008 |
| H041b | Age effect controlling for beta | +6.7%/mo (t 4.4) | +4.6%/mo (t 2.2) | — | Passed: not beta |
| H041c | Age vs size and past returns | +7.3%/mo (t 3.6) | +4.3%/mo (t 2.0) | — | Passed: not size or momentum |
| H041d | Age within top-50 liquid coins | +7.9%/mo (t 2.5) | +8.1%/mo (t 3.0) | — | Passed: stronger among liquid coins |
| H042 | Supply overhang (locked share) | −2.3%/mo (t −0.69), gate failed | not run | — | Not supported; does not absorb age |
| H043 | Abnormal-volume attention spikes | −1.2%/mo (t −0.68), gate failed | not run | — | Not supported |
| H044 | Listing waves predict alt-vs-BTC | −5.8% (t −1.04), gate failed | not run | — | Not supported |
| H045 | Taker-buy imbalance factor | +2.45%/mo (t 1.87), gate failed | not run | — | Not supported (narrow); absorbed by age |
| H046 | BTC variance risk premium times BTC | — (index starts 2023-06) | slope t 0.71 | not run | Not supported |
| H047 | BTC turn-of-month | +50 vs −0.5 bp/day (t 2.1) | −31 vs +32 bp (t −2.5) | not run | **Falsified** (reversed) |
| **H048** | **IVOL lottery effect** | −6.7%/mo (t −3.4) | −6.6%/mo (t −3.4) | **−11.1%/mo (t −6.1)** | **REPLICATED (holdout)** in log returns; simple-return book SR −0.25 / 0.80 (A2, F034) → P010 |
| H048b | IVOL in top-50; age+IVOL composite | −9.6%/mo (t −3.3); composite SR 1.6 (log) | −7.9%/mo (t −3.5); composite SR 1.6 (log) | — | Passed (stat.); composite simple SR 0.35 / 0.46 (A2) |
| H049 | Hourly realized skewness (lottery) | −3.3%/mo (t −1.5); nothing beyond IVOL | — | — | Rejected at discovery |
| H050 | Monthly funding level | −1.3%/mo (t −0.8); carry book SR 0.15 | — | — | Rejected at discovery (no holdout: funding spent) |
| H051 | IVOL/age concentrated in non-shortable coins | diff −1.0% (t −0.3) | diff +1.0% (t 0.3) | — | Not confirmed; shortable perp books SR −0.6 / 0.4 |
| A2 | Factor books in simple returns (E069) | age SR 0.15, IVOL −0.25, composite 0.35 | age 0.26, IVOL 0.80, composite 0.46 | not re-read | **Economic downgrade of H041/H048** (F034) |
| H052 | Tail-robust composite (long-only tilt; inverse-vol L/S) | tilt +1.1%/mo (t 0.9); inv-vol +2.2% (t 1.0) | tilt +1.9% (t 0.9) descr. | — | Rejected at discovery |
| H053 | Factor books outside leverage regimes | composite OFF −0.1%/mo (t −0.05); IVOL ON −9.0% (t −3.3) | — | — | Rejected at discovery |
| H054 | BTC short-variance premium (BVOL² − forward RV) | — | 0.080 (t 3.42), +8.4 vol pts | 0.036 (t 1.47), +5.5 vol pts, worst month −0.42 | Not replicated at threshold; premium positive but fragile |
| H055/H055b | Pre-FOMC drift (BTC; top-50 post-hoc) | BTC +106 bp (t 1.76); top-50 +135 bp (t 2.13) | top-50 −40 bp (t −0.54) | not run | Rejected / falsified in validation |
| H056 | BTC open-interest build-up → weak returns | slope −0.17 (t −1.2); ETH opposite sign | — | — | Rejected at discovery |
| H057 | Intraday same-hour periodicity (cross-section) | +1.8 bp/h (t 4.2) | +0.4 bp/h (t 0.9) | not run | Not replicated; decayed like other hourly effects |
| H058 | Book-depth imbalance (±1%) → next-hour BTC/ETH perp return | — (data from 2023) | +0.73 / +0.54 bp per s.d. (mean t 1.42); gone with lagged-return control | not run | Not passed; net −110% to −140%/yr |
| H059 | Listing-short capacity from bookDepth (design study) | — | bid depth 1% median $321k; $100k → 34 bp, $250k → 84 bp round trip | not read | Capacity $250k/event; edge, not liquidity, binds |
| H060/H060b | Coin-margined vs USDT-margined funding gap | dynamic −0.6 bp/wk (t −0.4) | static (post-hoc) +17.8 bp/wk (t 1.12), funding part ≈ 1%/yr | — | Rejected / not replicated |
| H061 | Stablecoin net issuance → next-week BTC | slope −0.019 (t −1.86), wrong sign | — | — | Rejected at discovery |
| H062 | Option costs of the BTC variance premium (design) | — | 1.63 vol pts all-in (2023-05..10 quotes) | — | Premium survives costs → prospective P011 |
| H063 | ETH variance premium (ETHBVOL² − forward RV) | — | 0.058 (t 2.19), +6.0 vol pts; ETH costs 1.77 vol pts | not run (family spent) | **REPLICATED in validation** → P012 |
| H064 | Alt-season persistence (top-50 alts vs BTC, 28d) | +0.033 (t 0.34); only 2019 | — | — | Rejected at discovery |
| H065 | Perp/spot volume ratio (leverage share) | −2.05%/mo (t −1.12); −1.0% with IVOL/age | — | — | Rejected at discovery |
| H066/H066b | Round-number crossings (continuation; post-hoc reversal) | −5.6 bp (t −3.4), opposite sign | reversal −1.7 bp (t −1.37); 2024 gone | not run | Rejected / not replicated |
| H067 | Leverage (funding) erodes the variance premium | — | BTC +0.099 (t 0.6), ETH +0.010 (t 0.06); premium highest after high funding | — | Falsified |
| H068 | Calendar-month return seasonality (cross-section) | −0.78%/mo (t −0.47) | — | — | Rejected at discovery |
| H069 | Entry funding predicts the listing short (P007 design) | pooled 2020–24: t 0.60, ρ 0.14 | — | spent | Not supported; no P007 variant |
| H070 | Unlock-short capacity from bookDepth (design) | — | bid depth 1% median $698k; $100k → 25 bp, $250k → 57 bp | not read | Capacity $100k/event |
| H071 | USDT premium over USDC → BTC | +38 bp/s.d. (t 0.97) | — | — | Rejected at discovery |
| H072 | Session drift (outside vs inside US hours) | +0.7 bp/h (t 0.64) | — | — | Rejected at discovery |
| H073 | CME weekend gap reversal (BTC) | +0.13 (t 0.61); fills = random-walk odds | — | — | Rejected at discovery |
| H074/H074b | 52-week-high nearness (alone; post-hoc conditional) | +1.26%/mo (t 0.59); conditional +5.35% (t 2.03) | conditional +0.33% (t 0.13) | — | Rejected / not replicated |
| H075 | Relative downside beta premium | −1.05%/mo (t −0.40) | — | — | Rejected at discovery |
| H076/H077 | Weekly reversal (top-100); volume × return interaction | −9 bp (t −0.16); interaction −249 bp (t −1.49, wrong sign) | — | — | Rejected at discovery |
| **H078** | **Hourly pump reversal (r > 15%, volume > 10×), CAR h+2..h+73** | −8.0% (t −5.2) | −8.2% (t −9.9) | **−11.4% (t −10.9)** | **REPLICATED (holdout)** |
| H078-S | BTC-hedged perp short after pumps (perp prices + funding) | — | +2.4%/trade, monthly t 1.89 (gate 2.0); funding −1.0%/trade | not run | Failed design gate → prospective P013 |
| H079 | Hourly crash rebound (small coins) | −10.1% (t −2.42): continuation | — | — | Rejected (wrong sign) |
| H079b/-S | Crash continuation (post-hoc); perp short after crashes | — | −9.2% (t −9.1); short +3.6%/trade (monthly t 4.45) | **mean +2.6%** (2025-10-10 cascade, 290 events, +19%); short **−11.2%/trade** | **Not replicated / failed** → P014 (ex market-wide hours) |
| H080 | Perp-over-spot basis leads spot (skip one bar) | −0.35 bp (t −1.1); unskipped +9.8 bp (t 25.8) | — | — | Rejected |
| H081 | Post-pump drift, days 4–30 | −0.27% (t −0.25) | — | — | Rejected |
| H082 | Stealth volume (burst, no price move) → rise | −0.94% (t −2.99), wrong sign; simple t −0.59 | — | — | Rejected |
| H083 | Quiet jumps reverse less than pumps (mechanism) | diff +4.3 pts (t 1.15), n 30 | — | — | Not supported (underpowered) |
| H084 | DefiLlama TVL growth (30d) → next month | +1.45%/mo (t 0.34) | (incidental +0.05%, t 0.03) | — | Rejected at discovery |
| H085/H085v | Fee growth → next month | not testable (coverage) | +3.80%/mo (t 0.89) | — | Not supported |
| H086/H086v | Fees-to-price vs own history | not testable (coverage) | +0.36%/mo (t 0.08) | — | Not supported |
| H087 | Average trade size (retail clientele), beyond volume | +0.77%/mo (t 0.19) | — | — | Rejected at discovery |
| H088 | Falling average trade size (retail surge) | −1.88%/mo (t −1.01), wrong sign | — | — | Rejected at discovery |
| H089 | Quarterly futures term premium (basis − realized funding) | −1.1%/yr (t −0.74) | — | spent family | Rejected at discovery |
| H090 | Pump reversal in coins > 1 year old (robustness) | −8.6% (t −3.92) | −8.3% (t −9.81) | not re-read | **Pass**: not a listing artifact |
| H091 | Combined listing + unlock + pump short book (design) | — | combined Sharpe −0.27; pump alone 1.41 | — | Not diversifying (listing tail, sizing) |
| H092 | Pump-short timing grid (selected on discovery) | all cells ≈ 0; H078-S config −0.15%/trade | selected +0.37%/trade (t 1.24) | — | Fail; P013 prior lowered |
| H093 | Volume collapse → underperformance / delisting | +0.36% (t 0.25), n 31 | — | — | Rejected at discovery |
| H094/H094b | Coinbase premium → BTC (7-day; post-hoc next-day) | 7d t 1.94; 1d t 2.43 | 1d +20 bp/s.d. (t 2.22), trade Sharpe 1.02 | **1d t 0.62**, Sharpe 0.22 | Rejected / failed holdout (decayed) |
| H095 | Weekend alt outperformance vs BTC | +22 bp/day (t 1.36) | — | — | Rejected at discovery |
| H096 | Coinbase-listing fade (CAR +1..+30 vs BTC) | −10.6% (t −2.56) | −25.3% (t −6.31), n 15 | −13.9% (**t −1.19**), n 28 | Not replicated (same sign) → P015 |
| H099 | Upbit KRW listing fade, CAR +1..+30 | +2.4% (t +1.03), n 18 | (−12.1%, t −2.42, descriptive) | (−20.5%, t −4.90, descriptive) | Rejected at discovery |
| **H099b** | **Upbit listing giveback days +1..+5 (post-hoc)** | −8.6% (t −6.56) | −6.6% (t −3.39) | **−10.9% (t −7.18); 5-day perp short +5.6%/trade, worst −20%** | **REPLICATED (holdout)** → P016 |
| H097 | Net exchange inflow (Coin Metrics) → BTC/ETH 7-day | BTC −28.6 bp/s.d. (t −0.88); ETH t 0.07 | — | — | Rejected at discovery |
| H098 | On-chain MVRV (capital-gains overhang) cross-section | −0.99%/mo (t −0.79); 0.00 with controls | — | — | Rejected at discovery |
| H100 | Pairs trading (distance method, top-50) | −1.76%/mo (t −0.68); worst portfolio −217% (MATIC/BNB shorts) | — | — | Rejected at discovery |
| H101 | Market-wide crash hour → basket rebound 72h | −0.34% (t −0.23), n 96; median +2.0%, LUNA −56% | — | contaminated, not used | Rejected at discovery |
| H102 | Upbit coin-level relative premium → Binance next week | — | — | — | Withdrawn before data (no browser→disk path for daily prices) |
| H104 | Bithumb listing giveback days +1..+5 (Upbit overlap excluded) | −2.2% (t −1.09); listing day only +2.1% | — | — | Rejected at discovery (no spike, no giveback) |
| H105 | Capacity of the Upbit 5-day short (design) | — | depth 1% $519k; $250k → 51 bp | — | Capacity $250k/event (P016 sizing) |
| H107 | Upbit giveback starts intraday (design): listing hour +1 → day-0 close | −3.19% (t −3.19), n 36 (disc + val pooled) | — | not read | Pass (design) → P017 |
| H108 | Upbit warning designation → rebound days +1..+5 | −0.34% (t −1.64), n 15 | — | — | Rejected (no rebound) |
| H108b | Upbit warning → intraday continuation T+1h → close (post-hoc) | −4.2% (t −6.58) | 3 events: inconclusive | not read | Inconclusive → P018 |
| **H111/H111v** | **Binance delisting announcement → days +1..+5** | 4 events: inconclusive | −12.4% (t −3.13), validation-only gate | **−24.1% (t −4.26)**; perp short mean +1.6%, worst −328% | **REPLICATED (statistical)** → P019 |
| H112 | Binance monitoring tag → days +1..+5 (validation-only) | — | −12.2%, 91% negative, 5 notices (t not computable) | not read | Inconclusive → P020 |
| H113 | USDT-perp delisting (spot kept) → coin rises | −5.5% (t −1.42), 9 notices; notice hour +14% | — | — | Rejected at discovery |
| H114 | Launchpool listings fade more than other listings (H030 split) | −5.7 pts (t −0.56), 20 vs 185 | — | spent | Rejected at discovery |
| H115/H115v | Hacked-protocol token → days +2..+30 | 8 events: inconclusive (−3.1%) | −7.5% (t −1.67), gate −2.0: fail | not read | Fail → P021 (large hacks, post-hoc) |
| H116 | Funding-interval switch (capped funding) → crowded side loses | — | 16 events: −10.4% (t −2.28, wrong sign) | not read | Inconclusive (too few) |
| H117 | Upbit KRW access → coins underperform (cross-section) | +1.76%/mo (t +1.54, wrong sign); −0.83% with controls | — | — | Rejected at discovery |
| H110 | Causal EMD trend vs H017 trend (top-50) | −0.43%/mo (t −1.20); EMD Sharpe 0.35 vs 0.77; non-causal EMD Sharpe 1.24 (look-ahead) | — | — | Rejected at discovery |
| H109 | Binance spot premium over multi-venue index → next week | +14.3 bp (t +0.34); next day +58 bp (t +2.5, wrong sign) | — | — | Rejected at discovery |
| H106 | BTC/market funding (z) → BTC 7-day return | +12.8 bp (t +0.22); alts t +2.26 wrong sign | — | — | Rejected at discovery |
| H103 | Wikipedia attention spikes → next month | not testable: median 4.5 coins/month (current-title pageviews start 2021–24) | — | — | Not testable (coverage) |
| H020 | Dead or dormant (leverage regime) | effects concentrated in ON | H007 & H016 alive in ON; H004, H002 not | — | Inconclusive overall; H007/H016 dormant |
| H021 | Regime-gated momentum & tail funding books | SR 1.45 / 1.63 (descr.) | SR 1.56 / 1.23 (descr.) | 0 ON days | Inconclusive → prospective P005 |
| H018 | 3–12m cross-sectional reversal | −5.7% (t −2.4) | −5.5% (t −2.1) | **+0.5% (t 0.15)** | Falsified in holdout |
| M1 → M1' | Inefficiency survives behind *mechanical* arbitrage barriers (no shorting), not thin capital per se | — | — | — | **Strongly supported**: tail fade only in non-shortable coins (−201 vs −12 bp, E022); corrects at perp listing (E023) |

Prospective (scored from 2026-11 data; P016 Upbit 5-day giveback, P017 early entry and P018 Upbit-warning intraday and P019 Binance-delisting drift, P020 monitoring tag, P021 large hacks added 2026-12-03; P022 trend filter 2026-12-04): P001 (H003), P002 (H002), P003 (rf-aware carry); … P013 (pump short), P014 (idiosyncratic crash continuation), P015 (Coinbase-listing fade), from 2026-11.

## 4. Active experiments
* None running. Prospective: P001–P003 (from 2026-11 data).

## 5. Dataset inventory (Binance archive, SHA256-verified; provenance `data/manifests/`)
| Dataset | Coverage | Notes |
|---------|----------|-------|
| Spot 1m BTCUSDT/ETHUSDT/ETHBTC | 2017-08..2026-10 | |
| Spot 1h, **588-symbol USDT universe** | listing..2026-10 | list scraped via browser 2026-11-29; excludes leveraged, stable/fiat, wrapped/gold, tokenized equities |
| USD-M perp 1h + funding | 87 symbols (2020-01..) + 374 tail symbols (downloading) | spot→perp map incl. 1000x contracts |
| USD-M metrics (5-min OI, ratios) | BTC 2020-09.., ETH + 20 alts 2021-12.. | off-grid/zero OI handled |
| Perp 1m BTC/ETH, premium index 1h | 2020-01.. | |
| USD-M bookDepth (±1..5% depth, ~30 s) | BTC/ETH 2023–24; 61 listing-event perps (entry/exit days) | validation only; no holdout depth downloaded |
| COIN-M perps funding + 1d klines | 49 coins, 2022-07..2024-12 | archive drops records at month ends (per-payment rates averaged per day) |
| DefiLlama stablecoin supply (all, USDT, USDC) | 2017-11.. (split by partition) | `scripts/fetch_stablecoins.py`; 2018 aggregate has coverage jumps |
| Coinbase first trading day, 284 USD products also on Binance | dates 2016..2026 | `data/raw/coinbase/coinbase_usd_first_day.txt` (browser) |
| Coinbase BTC-USD daily closes (whole USD) | 2017-12..2024-12 (raw); 2024-11..2026-10 (holdout, H094b only) | fetched via in-app browser; checksums in `other.jsonl` |
| DefiLlama TVL + daily fees, 303 Binance tokens | TVL 2019..; fees thin before 2023 (split by partition) | `scripts/fetch_defillama_fundamentals.py`; current-vintage (revised) histories; ticker-matched |
| Upbit KRW first trading day, 203 markets also on Binance | 2017-09..2026-11 | `data/raw/upbit/upbit_krw_first_day.txt` (browser, bisection) |
| Bithumb KRW first trading day, 293 markets also on Binance | 2018-04..2026-11 | `data/raw/bithumb/bithumb_krw_first_day.txt` (browser, bisection; KST dates) |
| Upbit announcements (6,072, 2017-10..2026-12): 93 warning designations with tickers | 2019..2026 | `data/raw/upbit/upbit_warning_designations.txt` (browser) |
| USDⓈ-M perp index prices (indexPriceKlines 1d), 461 perps | 2020-01..2026-10 (split by partition) | `scripts/fetch_index_klines.py` |
| Binance spot-delisting announcements (48, publish time) | 2018-10..2026-10 | `data/raw/binance/binance_spot_delist_announcements.txt` (browser, CMS API) |
| Binance monitoring-tag inclusion notices (26) | 2023-10..2026-11 | `data/raw/binance/binance_monitoring_tag_notices.txt` (browser) |
| Binance futures-delisting notices (74) | 2021-02..2026-10 | `data/raw/binance/binance_futures_delist_notices.txt` (browser) |
| DefiLlama hacks (1,388; 72 on Binance tokens ≥ $1M) | 2018..2026 | `scripts/fetch_defillama_hacks.py` |
| Wikipedia pageviews, 29 coin articles | 2015-07.. (split by partition) | `scripts/fetch_wiki_pageviews.py`; current title only |
| Coin Metrics Community: BTC/ETH exchange flows; MVRV + market cap for 73 native assets | 2010..2026-12 (split by partition) | `scripts/fetch_coinmetrics.py`; current vintage; market cap unused so far (fills the CoinGecko gap) |
Disk ≈ 34 GB free. S3 listing is unreachable from the shell; symbol lists come from the archive web
page via the built-in browser.

## 6. Holdout status (2025-01..2026-10)
Spent: hourly momentum/reversal/vol-regime (HO1–HO4), funding/carry (HO5), perp-listing events (HO6;
first attempt crashed before any output — logged). **Unspent: cross-sectional family (top-50 and
long-tail statistics)**, microstructure, other event types.

## 7. Open methodological issues
* **A2 rule (2026-12-01):** every economic statistic (book return, Sharpe, per-trade P&L) is computed in simple returns from
  the panel's daily returns (redenominations skipped). Log-return statistics are tests of predictability only.
* **Numerical safety:** numexpr 2.14 + numpy 2.4 miscomputes large pandas ops intermittently.
  Disabled in `src/__init__.py`; test guard; audit clean. Rule: registry results must reproduce in two
  fresh processes.
* H009's primary statistic (linear slope) was mis-specified for a decile-concentrated effect; the
  registered rule is honoured (INCONCLUSIVE). Future hypotheses should pre-specify a statistic
  matching the predicted shape.
* Permutation nulls at fixed costs test "better than random", not "profitable" — always pair with
  net-vs-zero.
* Event strategies: always report median trade and top-day share (H006 lesson).
* BH used for the validation family; Holm would be stricter.
* `xs_panel.build()` defaults to the original 92-symbol list (frozen H007); full universe via
  `symbols="all"`.

## 8. Known limitations
Single venue (Binance). OHLCV only; taker costs are schedule-based assumptions; tail-coin slippage
uncertain (30 bp/side base is a guess). No borrow availability data beyond perp listing. Exchange,
stablecoin and counterparty risks not modeled.

## 9. Ranked priorities (updated 2026-12-01, after amendment A2)
1. **Forward evidence decides the factor question.** P008–P010 book simple returns; F031/F033 are statistical regularities
   whose money value is unproven (F034). Score at 18 months; do not re-read the holdout for simple-return economics.
2. **Listing short (P007) is the best money result** (holdout +11.6% per trade, simple returns) but regime-dependent
   (+2.7% in 2023–24) and tail-exposed. Design work (sizing caps, number of concurrent names, exit timing) may use
   discovery/validation only.
3. **New data types** rather than more signals on the same OHLCV: other venues' public archives (cross-venue replication,
   short-constraint events beyond Binance), option quotes (net economics of the variance premium, F035), on-chain flows.
4. Closed this session (no further work): lottery variants (skewness), monthly funding level, OI build-up, pre-FOMC drift,
   intraday periodicity, tail-robust factor implementations.
5. The variance premium is the one positive premium found in both BTC and ETH (F035, F038): forward-scored as P011/P012.
6. Closed 2026-12-01 (session 5): book-depth imbalance, coin-vs-USDT margin funding gap, stablecoin issuance, perp-delisting
   events (too rare), alt-season persistence, perp/spot volume ratio.
   Closed 2026-12-02: CME weekend gap, 52-week high (incl. post-hoc conditional), downside beta (F042).
   Closed 2026-12-03: Coin Metrics on-chain signals — exchange net inflows (H097), MVRV overhang (H098) (F053).; pairs trading (H100, F054); market-wide cascade rebound (H101, F055).
7a. **Upbit listing giveback (H099b, F056)** is the second replicated event effect and the first event short whose money held up in
   the holdout with a bounded tail (5-day perp short +5.6%/trade, worst −20%). Forward-scored as P016; capacity $250k/event (H105). Intraday entry one hour after the KRW opening (H107) is forward-tested
   as P017.
7. **Pump reversal (H078, F043)** is the newest replicated effect (all three partitions). The perp short pays little after
   funding and entry slippage; forward-scored as P013 (12 months from 2026-11, score after 2027-11-04).
8. Crash continuation (H079b) failed its holdout on one market-wide cascade; event studies on thin coins must pre-specify
   cluster handling (F044). Idiosyncratic version forward-scored as P014.
9. Diminishing returns on Binance OHLCV: of the last 27 hypotheses (H058–H083) only H078 (pumps) replicated. Next value comes
   from forward scoring (P006–P014) and genuinely new data (other venues, on-chain, order books in the holdout window). P007 sizing: ≤ $100k per event keeps impact ≈ 35 bp round trip (H059).

## 10. Exact next actions
0. Not pursued (2026-12-04): Binance leverage-tier notices (batch tables mixing raises and cuts; 2021–22 too few single-coin cuts).
0. Not pursued (2026-12-03, timing only, no returns computed): a long from Upbit's listing announcement to the KRW opening.
   Upbit opens within 0.5 h of the notice in about half of the 2018–24 events; only ~16 of 36 had a gap ≥ 2 h, too few.
1. Let the daily job run; check `logs/paper_signals.log` monthly; first P008–P010 month closes 2027-01-01.
2. Bybit/OKX are unreachable from the shell (connection resets); Bybit's public archive opens in the in-app browser only
   (trade files per day, too heavy to pull that way). ETF-flow tables sit behind a bot check — not used.
3. Binance option `EOHSummary` covers only 2023-05-18..2023-10-23: used for H062 (costs ≈ 1.6 vol points); P011 scores the
   short-variance payoff net of that cost from 2026-12 (24 months).

## Session-end note (2026-11-30)
* **In flight:** background chain re-downloading BTC aggTrades 2023-09, 2023-11, 2024-03..06, stream-building
  the 7 missing BTC order months (`ORDER_STREAM=1`), then running the single H014b validation
  (`E030_order_size_impact validation` → `logs/E030_validation.log`) only if all 48 BTC+ETH months exist.
* **Next actions:** (1) check `logs/E030_validation.log`; if absent, rerun the chain in
  `logs/build_orders_validation.log` context; record V24 (H014b: gap > 0, t ≥ 1.65 required; discovery +0.19).
  (2) Long-side short-constraint filter (avoid non-shortable recent tail winners). (3) Forward-testing job
  scoring P001–P005 monthly. (4) Synthesis report.
* **Scheduled (2026-11-30, owner-approved):** Windows Task Scheduler task `CryptoQuantLab_ForwardUpdate`
  runs `scripts/forward_update.py` on the 3rd of each month at 10:00 local (as user admin, only while logged
  on); output appends to `logs/forward_update.log`, status in `research/registry/prospective_status.md`.
  Remove with: `schtasks /Delete /TN CryptoQuantLab_ForwardUpdate /F`.
* **Remote (2026-11-30):** pushed to https://github.com/tienhsiangkao/crypto_quant (branch `master`). Data folders
  (`data/raw`, `processed`, `holdout`, `prospective`, `paper`) are git-ignored and stay local; manifests,
  code, registry, findings, figures and reports are versioned. Push after each session: `git push`.
  The download provenance log is sharded by data month in `data/manifests/downloads/YYYY-MM.jsonl` (split from
  the 62 MB `downloads.jsonl` on 2026-12-01, verified record-for-record) to stay under GitHub's file limit.
* **Daily paper signals (2026-11-30):** Windows task `CryptoQuantLab_PaperSignals` runs
  `scripts/paper_signals.py` daily 12:00 local → `logs/paper_signals.log`, `research/registry/paper_status.md`,
  `data/paper/YYYY-MM-DD.json`. Remove: `schtasks /Delete /TN CryptoQuantLab_PaperSignals /F`.
  P005 should be scored from these logged books once the regime has ≥ 60 ON days.
* **P008 coin-age book (2026-12-01):** the daily task also runs `scripts/age_paper.py` (live runs only): forms a
  long-oldest / short-youngest quintile book on the first of each month, marks it at the next month start;
  ledger `research/registry/age_paper_ledger.csv`, status `research/registry/age_paper_status.md`. Not beta-hedged
  (young coins have higher beta, so single months swing ±10–15%).
* **P010 IVOL book (2026-12-01):** same script (`char="ivol"`): long lowest / short highest 30-day IVOL quintile;
  ledger `research/registry/ivol_paper_ledger.csv`, status `ivol_paper_status.md`.
* **P009 liquid coin-age book (2026-12-01):** same script, top-50 universe (≈ 10 per leg); ledger
  `research/registry/age_paper_top50_ledger.csv`, status `age_paper_top50_status.md`.
* **P007 new-listing ledger (2026-12-01):** the daily task also runs `scripts/listing_paper.py` (live runs only):
  detects new spot USDT symbols via data-api.binance.vision (public mirror, no keys; seen-set
  `data/manifests/spot_symbols_seen.json`), paper-shorts the perp vs the basket from d0+2 to d0+62; ledger
  `research/registry/listing_paper_ledger.csv`, status `research/registry/listing_paper_status.md`. Matches E044 to
  ≈ 1 bp per event on 2024 listings (lifecycle test).
* **P006 unlock ledger (2026-12-01):** the same daily task runs `scripts/unlock_paper.py` (live runs only):
  monthly DeFiLlama snapshot → `data/raw/defillama/snapshots/YYYY-MM-DD/`; ledger
  `research/registry/unlock_paper_ledger.csv` (scheduled → open → closed / skipped / cancelled); status
  `research/registry/unlock_paper_status.md`. Price/market pipeline matches xs_panel (market corr 0.99999, event
  excess-return corr 0.99997 on Apr–Jun 2024). As-of day is now the latest UTC day whose prior-day files are
  published (the 2026-11-30 run had an empty H021a universe because the perp file was not yet out; regime OFF).
* **P011/P012 short-variance ledger (2026-12-01):** the daily task also runs `scripts/vrp_paper.py` (live runs only): opens a
  BTC and an ETH month at each month start from the BVOL index, marks it 30 days later (`research/registry/vrp_paper_ledger.csv`,
  `vrp_paper_status.md`). Checked on 2024 months: identical to E072's values.
