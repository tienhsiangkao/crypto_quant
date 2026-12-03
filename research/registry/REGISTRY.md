# Hypothesis Registry

Rules: entries are append-only. Criteria are frozen at registration (timestamp below) and never
edited after a test is run. Status changes are appended as dated lines under each entry.
Common criteria (PROTOCOL.md §2): REPLICATED requires same sign, validation effect ≥ 1/3 of
discovery effect, pooled one-sided sign-flip p < 0.05, BH q ≤ 0.10 across the validation family,
and same sign in ≥ 2/3 core assets (unless asset-specific by construction).

Common data/definitions: Binance spot 1m → hourly bars, BTCUSDT/ETHUSDT/ETHBTC; code
`src/signals/hourly.py` (frozen at git commit of registration); null = shared-sign-flip wild
bootstrap (`research/experiments/E005_null_calibration.py`), 400 draws.

---

## H001 — 24-hour echo reversal  (registered 2026-11-29, EXPLORATORY → under test)

* **Question:** Does an hourly return predict the return in the same clock hour one day later?
* **Formulation:** ρ24 = corr(u_t, u_{t−24}), u_t = clip(r_t/σ_{t−1}, ±6).
* **Mechanism (conjectured):** "window drop-out". A population of agents trades on rolling
  24-hour statistics (24h % change shown on every exchange/app, 24h-lookback bots). When a large
  return r_{t−24} leaves the 24h window, their signal jumps by −r_{t−24}, producing a flow of
  opposite sign. Alternative: some daily periodic hedging/rebalancing process (would show
  clock-hour concentration; E003 found it spread over most hours).
* **Observable predictions:** (i) sharp onset at exactly 24h lag at 5-min resolution (seen in
  discovery: onset at lag 288, decays over ~25 min); (ii) stronger in USDT-quoted pairs than in
  ETHBTC (24h displays are USD-centric); (iii) driven by large lagged moves (|u|>2).
* **Discovery evidence (2018–2022):** BTC −0.031, ETH −0.033, ETHBTC −0.009; pooled −0.024,
  sign-flip z = 5.3. Negative every year for BTC and ETH. Search breadth: 48 lags × 3 assets
  scanned before selection (lag chosen post hoc → validation is the real test).
* **Success (validation 2023–2024):** pooled ρ24 ≤ −0.008 (1/3 of discovery), one-sided p<0.05,
  BTC and ETH both negative. **Falsified if** pooled ρ24 ≥ 0 or p > 0.20.
* **Economic note:** expected reversal ≈ 0.1σ_h after |u|>2 moves (~7–10 bp) — below a
  taker round trip. Prior expectation: statistically real, not standalone-tradable.

## H002 — Multi-scale time-series momentum (registered 2026-11-29)

* **Formulation:** b = slope of y_24 on S = mean_{L∈{12,24,72,168}} z_L (vol-standardized).
* **Mechanism candidates:** slow information diffusion / under-reaction; trend-following flows
  (feedback); time-varying drift (bull/bear regimes) which is *not* exploitable alpha unless
  predictable ex ante. Momentum in ETHBTC (a relative price) argues against pure market drift.
* **Discovery:** BTC 0.088, ETH 0.092, ETHBTC 0.135; pooled 0.105, z = 4.1. **Warning:** BTC
  negative in 2021 (−0.054) and 2022 (−0.009) — possible decay.
* **Success:** pooled b ≥ 0.035, one-sided p<0.05, ≥2/3 assets positive. **Falsified if**
  pooled b ≤ 0 or p > 0.20.

## H003 — Volatility-regime sign switch at short horizons (registered 2026-11-29)

* **Formulation:** D = mean over (L,H)∈{(1,1),(4,1),(1,4),(4,4)} of [b_lowvol − b_highvol],
  high-vol ⇔ σ_t > trailing-90-day median of σ.
* **Mechanism:** liquidity provision (Campbell–Grossman–Wang 1993; Nagel 2012): in turbulent
  markets, liquidity-demand shocks dominate short-horizon moves and revert; in calm markets moves
  carry information and continue. Predicts reversal under high vol, momentum under low vol.
* **Discovery:** BTC 0.063, ETH 0.052, ETHBTC 0.030; pooled 0.048, z = 4.8; positive every year.
* **Success:** pooled D ≥ 0.016, one-sided p<0.05, ≥2/3 assets positive. **Falsified if**
  pooled D ≤ 0 or p > 0.20.

---

## Queued (not yet registered for testing)

* Q-funding: perp funding level / changes → future spot/perp returns, basis convergence.
* Q-xsec: cross-sectional residual momentum / reversal in a point-in-time liquid universe.
* Q-leadlag: BTC→ETH 1-minute lead (E001: 0.085 in 2018 → 0.018 in 2022; decaying efficiency).
* Q-funding-hours: lag-24 reversal strongest at 00:00 and 16:00 UTC target hours (funding times).

---

## H002-S1 — TSMOM perp strategy, economic test (registered 2026-11-29, after V1–V3)

* **Spec (frozen = `research/experiments/E006_tsmom_economics.py` at registration commit):**
  w* = clip(S/2,−1,1)·min(2, 0.40/σ_ann); taker at close t+1; no-trade band 0.25; costs
  3/5.5/8 bp per side; actual Binance USD-M funding. BTCUSDT and ETHUSDT perps, 50/50.
* **Discovery (2020–2022):** net SR (base) BTC 0.94, ETH 0.96, portfolio 1.07; beta ≈ 0;
  shifted-signal-null p 0.015 / 0.045. By year: 2020 ≈ 2.0, 2021 ≈ 0.0, 2022 0.4–0.8.
  Band sensitivity non-monotone (0 → 0.03/0.32; 0.5 → 0.56/0.43): costs matter a lot.
* **Success (validation 2023–2024):** portfolio net SR (base) ≥ 0.5, portfolio net SR
  (pessimistic) ≥ 0, and shifted-signal-null p < 0.10 for ≥ 1 asset with the other's SR > 0.
* **Falsified if:** portfolio net SR (base) ≤ 0.
* Holdout use: only if success; a single run of the identical spec on 2025-01..2026-10.

### Holdout test plan for H001–H003 and H002-S1 (registered 2026-11-29, before any holdout read)
Single run each on 2025-01-01..2026-10-31 with code at the commit that adds this paragraph.
H001–H003: same success/falsification thresholds as their validation criteria.
H002-S1: same thresholds as its validation criteria.
Outcome language: pass → status "REPLICATED (holdout)"; fail → record as a failure in the holdout
with the decline in effect size; no re-specification is allowed on the holdout afterwards.

---

## H004 — Cross-sectional funding crowding reversal (registered 2026-11-29)

* **Question:** Among liquid perps, do coins with the highest recent funding (crowded longs)
  underperform those with the lowest/negative funding (crowded shorts), beyond the funding paid?
* **Formulation:** quintile sort each day (00:00 UTC) on f24 = funding settled in the last 24h,
  point-in-time top-40-by-volume universe; statistic = mean 3-day forward perp *price* log-return
  spread Q1(low f) − Q5(high f), NW t (lag 6). Code: `E008_funding.py`.
* **Mechanism:** funding measures the premium leveraged longs pay to hold exposure, i.e. demand
  pressure from constrained, leverage-seeking traders (cf. Frazzini–Pedersen "betting against
  beta" style leverage constraints; Brunnermeier–Pedersen funding liquidity). Crowded longs are
  vulnerable to forced deleveraging (liquidations) → subsequent underperformance; crowded shorts
  are vulnerable to squeezes. Alternative explanations: compensation for squeeze/tail risk
  (shorting high-funding names loses in melt-ups), or a proxy for short-term overreaction.
* **Discovery (2020-02..2022-12):** spread 71.7 bp/3d, t = 2.72 (+36.8 bp funding leg);
  FM slope controlling for past-7d return still negative (t ≈ −1.9). Search breadth: 3 horizons ×
  2 specifications + 2 time-series assets. 2022 weaker than 2020–21.
* **Success (validation 2023–2024):** spread ≥ 24 bp/3d and NW t ≥ 1.65. **Falsified if**
  spread ≤ 0.

## H004-S1 — Cross-sectional funding book (registered 2026-11-29)

* **Spec (frozen = `E009_funding_xs_strategy.py`):** dollar-neutral, w = −rank_c(f24), gross 1,
  staggered 3-day holding, execution at 01:00 UTC (1h delay), taker 8/15/30 bp per side, actual
  funding. **Discovery:** net SR 1.79 (base), 1.00 (pess.); price 34%/yr, funding 19%/yr, costs
  16%/yr; turnover 109×/yr; by year 2.8 / 2.5 / −0.19; permutation p = 0.005.
* **Success:** validation net SR (base) ≥ 0.5, net SR (pess.) ≥ 0, permutation p < 0.10.
  **Falsified if** base net SR ≤ 0. Holdout: single run if success, same thresholds.

---

## H005 — Liquidation overshoot explains the high-vol reversal leg of H003 (stated in MN001, 2026-11-29)

* **Prediction:** in high-vol hours, reversal after down-moves concentrates in hours where open
  interest falls sharply (forced long deleveraging); down-moves with rising OI (new shorts) revert less.
* **Discovery test (E011/E011b, BTC 2020-10..2022-12, ETH 2021-12..2022-12):**
  - u × ΔOI interaction: right sign, not significant (block-permutation p 0.20–0.43).
  - High-vol down-moves, BTC: OI falls −0.10σ vs OI rises −0.17σ (opposite of predicted ordering).
  - Extreme OI drops (dOI_z < −2), pooled: continuation −0.02σ (1h) / +0.03σ (4h) vs −0.05 / −0.06
    for all other high-vol down-moves → no concentration in cascade hours.
  - Aggressive taker flow beyond the move predicts slightly *more* continuation (BTC 4h t 2.2).
* **Status 2026-11-29: REJECTED at discovery for BTC/ETH** (prediction failed; no validation spent).
  Pending cross-sectional replication on 20 alt perps (E012) before closing the family.
* **Exploratory by-product (not a registered hypothesis):** high-vol *up*-moves with extreme OI drop
  (short squeezes, n = 124) reverted −0.22σ over 4h. Selected from ~40 cells.

---

## H006 — Short-squeeze fade (exploratory from E011b; tested E012 T2, E015) — REJECTED at discovery (2026-11-29)

* Event: perp hour with u > 1, high-vol regime, dOI_z < −2; short one bar later, cover 3h later.
* E012 alts-only pre-stated test: −0.25σ (4h) vs −0.08σ, day-clustered p = 0.17.
* E015 economics (22 perps, 2020-10..2022-12, base costs): mean net +40 bp, **median −0.1 bp**,
  hit rate 50%. Total +23,269 bp of which **2022-05-11 (LUNA) +23,187 and 2022-11-08 (FTX)
  +11,541**; ex-these two days the strategy loses ≈ −11,500 bp. Top-10 days = 208% of P&L.
* Verdict: the apparent edge is two crash days. No validation spent.

## H005 update (E012, 22 perps): liquidation leg again unsupported (alts-only p 0.24–0.33). CLOSED.
## H003 cross-sectional replication (E012 T3, discovery): u×highvol = −0.031, 95% CI [−0.058, −0.006].

---

## C001-S — BTC/ETH cash-and-carry funding harvest (registered 2026-11-29)

* **Nature:** risk premium / structural carry, not a mispricing. Long spot, short USD-M perp,
  50/50 BTC and ETH, always on, entered once (spec: `E014_cash_and_carry.py`, variant
  `majors_always`; costs BTC/ETH spot 8 bp + perp 5.5 bp per side; actual funding; forced exit if
  a leg stops trading; numerics fix of commit 0829e01).
* **Economic mechanism:** leverage-constrained / retail demand for long exposure via perps pays a
  funding premium to whoever supplies the short side (funding ≈ price of leverage). Persists while
  that demand exceeds arbitrage capital; compresses when carry capital grows or demand falls.
* **Discovery (2020-03..2022-12):** net 16.0%/yr, funding 18.1%, basis ≈ 0, weekly SR ≈ 4.4,
  maxDD −0.8%; 2022 only +2.5% (bear-market funding near zero/negative).
  Variant with funding filter (`majors_filtered`, enter f7 ≥ 0.05%, exit f7 < 0): 15.1% — worse.
* **Success (validation 2023–2024):** net ≥ 5.0%/yr (≈ the USD risk-free rate in 2023–24, i.e.
  positive excess return), weekly Sharpe ≥ 1.0 *of the raw P&L*, maxDD > −10%.
  **Falsified if** net < 2%/yr (clearly below risk-free).
* **Holdout:** single run of the identical spec if validation succeeds; same thresholds except the
  risk-free hurdle is 4.0%/yr for 2025–26.
* **Known non-modeled risks:** exchange counterparty (cf. FTX 2022), collateral/margin on the
  short leg during rallies (capital efficiency ≈ 1/(1+margin)), stablecoin de-peg, funding-rate
  regime change (e.g. fee/formula changes). These are not in the backtest.

---

## H007 — Cross-sectional BTC-residual momentum (registered 2026-11-29)

* **Question:** do coins whose BTC-beta-adjusted returns were high over the past 3–30 days keep
  outperforming over the next week?
* **Formulation:** S = mean rank of residual log returns over L ∈ {3,7,14,30} days; statistic =
  mean daily Fama–MacBeth slope of 7-day forward residual return on rank-centred S; NW t (lag 14).
  Point-in-time top-50 spot universe incl. delisted coins; relaunch-safe ages. Code `E017`, `xs_panel`.
* **Mechanism candidates:** slow diffusion of coin-specific information/attention among
  retail-dominated holders (under-reaction); attention-driven flows and narrative rotation that
  persist for weeks; or compensation for crash risk of winners. Unlike equities there is no
  1-week reversal: liquidity-provision reversal appears weaker than continuation in crypto alts.
* **Discovery (2018-03..2022-12):** 212 bp/7d per unit rank (t 3.3); winsorized t 3.2; 1-day
  delay t 3.1; ex-top-5 coins t 2.2; decile spread 232 bp/7d (median-of-medians 51 bp); positive
  each year (2019 t 1.0, 2020 2.7, 2021 1.7, 2022 1.1). Search: 80-cell surface (E016), composite
  chosen as an average over the plateau rather than the best cell.
* **Success (validation 2023–24):** slope ≥ 71 bp and NW t ≥ 1.65. **Falsified if** slope ≤ 0.

## H007-S — Beta-neutral perp book on H007 (registered 2026-11-29)

* **Spec (frozen = `E018_xs_mom_strategy.py`):** rank weights, dollar-neutral gross 1, BTC-perp beta
  hedge, staggered 7-day holding, 01:00 UTC execution (1h delay), costs alts 8/15/30, BTC 3/5.5/8 bp
  per side, actual funding.
* **Discovery (2020-03..2022-12):** net 36.7%/yr, SR 1.50 (pess. 1.17), maxDD −22%, beta 0.001,
  turnover 57×, permutation p 0.010; by year SR 2.81 / 1.64 / −0.24.
* **Success (validation):** net SR (base) ≥ 0.5, net SR (pess.) ≥ 0, permutation p < 0.10.
  **Falsified if** base net SR ≤ 0. Holdout (unspent for the cross-sectional family): single run
  of both H007 and H007-S if validation succeeds, same thresholds.

---

## M1 — Meta-hypothesis: predictability decays with arbitrage capital (registered 2026-11-29)

Observation across H001, H002-S1, H004, H007, C001: effects strong in 2018–2021 weakened or vanished
in 2022–2026 among the most liquid instruments. M1: inefficiency is inversely related to the
arbitrage capital deployed per instrument; it should persist longer and be larger where capital is
thin (less liquid coins), at the cost of higher trading costs and lower capacity.

## H008 — H007 momentum in the long tail (pre-registered BEFORE downloading tail data, 2026-11-29)

* **Data:** full Binance spot USDT universe (588 symbols after excluding leveraged tokens,
  stablecoins/fiat, wrapped/gold and tokenized equities; list in
  `data/manifests/spot_usdt_universe_2026-11-29.json`).
* **Formulation:** identical H007 composite and statistic, applied to point-in-time volume ranks
  **51–200** (age ≥ 60 days), BTC-residual returns, 7-day horizon.
* **Predictions:** (a) validation 2023–24 slope ≥ 71 bp/7d and NW t ≥ 1.65 (same bar as H007);
  (b) the tail slope exceeds the top-50 slope in the same period (24.4 bp, V8).
  Discovery-period (2018–2022) tail values are reported descriptively before the validation run.
* **Falsified if** validation slope ≤ 0.
* **Economic caveat registered now:** tail costs assumed 30 bp/side (base) and 60 bp (pess.);
  many tail coins lack perps, so shorting may be unavailable → economic test (if any) will be a
  long-only top-quintile tail basket hedged with BTC/ETH perps.

### H008 discovery (descriptive, reported before validation as registered) — E019, 2026-11-29
Full-universe top-50: +141 bp (t 2.44). Tail 51–200: **−145 bp (t −2.62)**; 51–100 −45 (t −0.7);
101–200 −260 (t −4.53). The tail shows *reversal*, contradicting prediction (a) of H008 already in
discovery. Validation will still be run once as registered.

## H009 — Long-tail winner fade (registered 2026-11-29 from DISCOVERY only, before any tail validation read)

* **Question:** do recent outperformers among less-liquid coins (volume ranks 51–200) subsequently
  underperform?
* **Formulation:** same H007 composite S (BTC-residual, L ∈ {3,7,14,30}), universe ranks 51–200
  (window fixed a priori as H008's, not the strongest sub-window). Primary statistic: FM slope of 7-day
  residual forward return on rank-centred S (E019 `tail51_200`). Secondary: demeaned 7-day residual
  forward return of the top decile of S (E020).
* **Mechanism candidates:** (i) liquidity provision — price pressure from attention-driven buying in
  thin books reverts (Avramov–Chordia–Goyal 2006: reversal concentrated in illiquid assets);
  (ii) pump-and-dump / coordinated pumps in small caps; (iii) supply events (unlocks, emissions)
  sold into strength. All predict the effect sits in winners, not losers — which discovery shows.
* **Discovery (2019-06..2022-12):** slope −145 bp (t −2.62); winner decile −160 bp/7d (t −4.13,
  median-of-medians −387 bp); loser decile −31 bp (no bounce). Winner decile by year: 2020 −47,
  2021 −201, 2022 −223 (strengthening, unlike every top-50 effect).
* **Success (validation 2023–24):** primary slope ≤ −48 bp and NW t ≤ −1.65; secondary winner-decile
  mean ≤ −53 bp. **Falsified if** primary slope ≥ 0.
* **Economic note:** exploiting it requires shorting tail winners (perps where listed, or margin);
  an executable test needs tail perp data (not yet downloaded) — to be registered separately.

## H009-S — Long-tail winner-fade perp book (thresholds registered 2026-11-29 BEFORE any E021 output)

* **Spec:** `E021_tail_fade_strategy.py` at commit b92f473 (short top-decile composite winners among
  volume ranks 51–200 with a tradable perp, equal weight, BTC beta hedge, 7-day staggered holding,
  01:00 UTC execution, tail costs 15/30/60 bp per side, actual funding).
* **Discovery gate (2020-06..2022-12):** proceed to validation only if base net SR ≥ 0.5 and the
  10 best days contribute < 50% of net P&L.
* **Success (validation 2023–24):** base net SR ≥ 0.5; pessimistic net SR ≥ 0; permutation p < 0.10;
  top-10-day share < 50%. **Falsified if** base net SR ≤ 0.
* **Holdout (2025-01..2026-10):** single run if validation succeeds; same thresholds.
* **Spec amendment v2 (2026-11-29, before any E021 output was produced):** add a data-integrity
  tradability filter — a coin is shortable on day d only if |log(perp / (scale·spot))| < 10% at d.
  Reason: 17/461 spot–perp pairs show delisting dislocations or token-identity breaks (BTCST, STRAX,
  LUNA, CVC, FTT …) that would create fictitious P&L. Thresholds unchanged.
* **H009-S discovery result (E021, 2026-11-29, reproduced in 2 processes):** base net SR −1.30,
  maxDD −99%, short leg −110%/yr, hedge leg +27%/yr; by year 2020 +1.86, **2021 −3.37**, 2022 +0.28;
  permutation null median −1.14 (p 0.91). **Fails the discovery gate → REJECTED; no validation spent.**

---

## H010 — Perp listing removes the short-sale constraint → overpricing corrects (registered 2026-11-29)

* **Mechanism:** Miller (1977) / limits to arbitrage. E022 showed the tail winner fade exists only in
  non-shortable coins. A Binance USD-M perp listing makes a coin shortable; prices should then fall,
  more so for coins with larger pre-listing run-ups (more accumulated overpricing). Competing
  explanations: listing-selection on pumps followed by generic mean reversion; "sell the news".
* **Events:** first perp bar of a coin with ≥ 60 days of prior Binance spot trading (E023 rules).
* **Discovery (94 events, day 0 in 2020-01..2022-11):** run-up CAR_mkt[−30,−1] +44% (t 4.4);
  announcement [−3,−1] +18% (t 2.9); post CAR_mkt[+1,+30] all −10.4% (t −1.75);
  **high run-up tercile (runup_mkt ≥ 0.5398): −26.5% (t −3.4, n 32)**. BTC-hedged 30-day short of
  the new perp, net of 30 bp/side and actual funding, high tercile: mean +19.4%, median +22.2%,
  hit 88%, worst −111% (BAND 2020). Shorts *receive* funding on new perps (+4.0%/30d, t 4.4).
  Search breadth: 9 windows × 2 benchmarks, 3 run-up terciles; by year post30 −5.7% / −21% / +7.0%.
* **H010 (statistical) success, validation (day 0 in 2023-01..2024-11):** among events with
  runup_mkt ≥ 0.5398 (fixed cutoff), mean CAR_mkt[+1,+30] ≤ −8.8% and month-clustered t ≤ −1.65.
  Secondary: all-event mean CAR_mkt[+1,+30] < 0. **Falsified if** high-run-up mean ≥ 0.
* **H010-S (economic) success, validation:** for the same high-run-up events, BTC-hedged 30-day
  short of the perp (entry 01:00 day+1), net of 30 bp/side and actual funding: mean > 0, median > 0,
  hit rate ≥ 55%. **Falsified if** mean ≤ 0 and median ≤ 0. Tail risk (worst event) reported.
* **Holdout:** single run of both if validation succeeds; same thresholds.
* Note: if fewer than 10 high-run-up events occur in validation, the test is INCONCLUSIVE by
  insufficient sample (registered now).

---

## H011 — Multi-venue short-constraint removal + placebo (registered 2026-11-29, before any 2023+ E024 output)

* **Events (E024):** FIRST = first perp on Binance or Bybit for a coin with ≥ 60 days of Binance spot;
  PLACEBO = Binance perp listing ≥ 30 days after a Bybit perp (coin already shortable).
* **Discovery (d0 < 2022-12-01):** FIRST all n 107, CAR_mkt[+1,+30] −10.6% (t −2.08); FIRST high
  run-up (≥ 0.5398) n 35, −23.6% (t −3.02, median −32.9%); Bybit-first n 21, −5.1% (t −1.36);
  PLACEBO n 6, +8.5% (t +0.66).
* **Success (validation, d0 2023-01..2024-11):** (a) FIRST high-run-up CAR_mkt[+1,+30] ≤ −7.9% with
  month-clustered t ≤ −1.65; (b) mechanism: PLACEBO mean CAR_mkt[+1,+30] > FIRST-all mean, and
  FIRST-all mean < 0. **Falsified if** (a) mean ≥ 0. INCONCLUSIVE if < 10 high-run-up FIRST events
  or (for (b)) < 10 PLACEBO events.
* **Holdout:** spent for this family (HO6) → confirmation beyond validation is prospective only.
* **Limitations registered now:** FTX/OKX/other venues not covered (some FIRST events are not truly
  first); Bybit archive starts ~2020-03; tradable proxy uses Binance spot returns and omits funding.

## H011-S — Tail-controlled first-shortability short (E025, 2026-11-29) — REJECTED at discovery, no validation spent

* Hourly-path simulation of FIRST events (2020–22): stops {15, 25, 40%, none} × selection {HIGH, ALL}
  × entry day {1, 3, 7} = **24 configurations** (entry-day dimension added after the first 8; documented).
  Stop fills at max(stop, hour close) + 1%; BTC beta hedge; Binance funding where available; 30 bp/side.
* Best configuration: HIGH, entry day 7, no stop — mean +7.4%, median +14.2%, hit 83%, worst −154%,
  mean R +0.07 (t 1.24) — within the range expected for the maximum of 24 noisy configurations.
  All stop rules: mean R between −0.12 and +0.15 (|t| < 1); stops are hit in 31–71% of trades because
  prices squeeze further before declining. Annual return at 1% risk per event: −1.8% … +4.6%.
* No rule meets a reasonable bar → not registered for validation.

## H012-S — Squeeze-hedged pair (E026) (registered 2026-11-29 after the pre-declared discovery gate passed)

* Discovery (gate passed): primary HIGH / pair stop 40%: mean +42.5% per event, median +29.0%, t 2.6,
  hit 74%, worst −46.8% (n 35). **Adversarial decomposition (recorded before validation):** short leg
  +3.7% mean vs basket leg +37.0% (2021 alone +53.5%); pair std 0.97 > naked-short std 0.54 — the
  basket is not acting as a hedge; the result is driven by long exposure to pumped coins in the
  2021 alt season (the momentum factor that failed validation as H007).
* **Prediction recorded now: FAIL in validation** (pumped coins did not outperform in 2023–24; tail
  winners faded, H009).
* **Success (validation):** primary mean > 0 with t ≥ 1.65, median > 0, worst ≥ −60%.
  **Falsified if** primary mean ≤ 0.

---

## H013 — Microstructure mechanism of H003: temporary price impact rises with volatility (registered 2026-11-29, before any computation)

* **Model (per UTC day, 1-minute bars):** r_t = a + Σ_{k=0}^{30} b_k q_{t−k} + e_t, with
  q_t = (2·taker_buy_base − volume)_t / rolling-1-day std(q) (aggressor-signed volume) and r_t the
  1-minute log return. Immediate impact b_0; cumulative impact B30 = Σ_{k=0}^{30} b_k.
  Temporary share τ = 1 − B30 / b_0 (fraction of the immediate impact that reverses within 30 min).
* **Regimes:** day is high-vol if its realized 1-minute volatility exceeds the trailing-90-day median
  (ex-ante median, same idea as H003).
* **Prediction (liquidity-provision explanation of H003):** mean τ(high-vol days) − mean τ(low-vol
  days) > 0. Vol-feedback explanation predicts ≈ 0 (reversal unrelated to flow).
* **Data:** Binance spot 1m klines, BTCUSDT and ETHUSDT (pooled). Discovery 2018-01..2022-12; one
  validation run 2023–24. Day-level inference: Welch t on day-level τ, plus block bootstrap by month.
* **Success (validation):** pooled Δτ > 0 with t ≥ 1.65 and same sign in both assets.
  **Falsified if** pooled Δτ ≤ 0.
* **Trade-level extension (exploratory, E028):** sampled aggTrades days; split q into large
  (≥ $100k notional per aggregated trade) and small flow; report τ by size bucket and regime.
* **H013 status 2026-11-29: FALSIFIED in validation** (Δτ −0.022, t −1.74). See validation_log V17.

## H014 — Trade-size heterogeneity of price impact (registered 2026-11-29, before any aggTrades analysis)

* **Question:** is the impact of large aggressive trades (≥ $100k per aggregated trade) more permanent
  (informed flow, Kyle 1985) or more temporary (forced / stop-run / liquidity-demanding flow) than that
  of small trades (< $10k)?
* **Model:** per UTC day, 1-minute regression of r_t on lags 0..30 of three standardized signed-notional
  flows (small, mid, large; each scaled by its own trailing-1-day std); τ_bucket = 1 − B30/b0 per bucket.
  Statistic: mean over days of (τ_large − τ_small); also by regime (high/low vol as H013).
* **Two-sided:** discovery (2018–2022, BTC+ETH spot aggTrades) fixes the sign; **validation 2023–24
  must show the same sign with t ≥ 1.65**. Secondary: whether the large-minus-small gap differs by regime.
* Days with < 50 large trades are excluded (registered now).
* **H014 amendment (2026-11-29, before analysis):** per-minute features store large-trade notional, not
  counts → exclusion rule becomes "days with < 50 minutes containing large-trade flow". Code: E028.

## H015 — Volatility feedback as the mechanism of H003's high-vol reversal (registered 2026-11-29, before computation)

* **Model (hourly, BTCUSDT + ETHUSDT spot):** v_t = log(sqrt(RV_t)) − log(σ_{t−1}), RV_t = sum of squared
  1-minute log returns in hour t (vol shock); u_t, σ, y_H as in src/signals/hourly.py.
  y4_t = a + b1·u_t + b2·v_t + b3·u_t·hv_t + e_t (HAC, 12 lags), and b2 estimated separately on hours
  with u_t > 0 and u_t < 0.
* **Prediction (vol feedback):** b2 > 0 overall AND in both up- and down-move subsamples (future
  return rises with the vol shock irrespective of the move's sign).
* **Success (validation 2023–24, pooled assets):** b2 > 0 with t ≥ 1.65 overall, and b2 > 0 in both sign
  subsamples. **Falsified if** overall b2 ≤ 0. Discovery 2018–2022 reported first.

## H016 — Funding crowding reversal survives in tail perps (M1 prediction; registered 2026-11-29 before any tail-funding computation)

* **Prediction from M1:** H004 died among the top-40 perps after 2021 because arbitrage capital arrived;
  among less-liquid perps (perp-volume ranks 41–150) the low-minus-high funding effect should persist.
* **Statistic:** E008 (`variant=tail`): daily quintile sort on f24 within ranks 41–150; mean 3-day
  forward perp price spread Q1(low f) − Q5(high f), NW t. Economics: E009 (`variant=tail`), same rules
  as H004-S except universe; costs 8/15/30 bp per side (as H004-S; tail slippage likely higher).
* **Success (validation 2023–24):** spread ≥ max(24 bp, one third of the discovery spread) and NW t ≥ 1.65.
  Economic: E009 tail base net SR ≥ 0.5. **Falsified if** validation spread ≤ 0.
* **Holdout:** funding family holdout spent (HO5) → prospective only beyond validation.
* **H016 discovery (2020-02..2022-12, ranks 41–150):** Q1−Q5 3d spread +61.3 bp (t 2.72); 1d +30.6 (t 3.58);
  FM slope −52 bp (t −1.76). E009 tail: net SR base 1.07 (opt 1.54, pess 0.06), by year 2.22/1.51/−0.34.
  → validation bar: spread ≥ 24 bp, t ≥ 1.65; economic SR ≥ 0.5. (E008 tail variant skips days with < 15
  members, fixed before results were read; top-40 path unchanged.)
* **H016 status: NOT REPLICATED** (validation spread +4.9 bp, t 0.39; strategy SR −0.64).

## M1 revised (2026-11-29) → M1': inefficiency survives where arbitrage is *mechanically blocked*, not merely where capital is thin
Evidence: shortable instruments decayed at every liquidity tier after 2021 (H004 top-40, H016 ranks
41–150, H007 top-50); the effects that survive are confined to coins that cannot be shorted (H009:
−201 bp/wk non-shortable vs −12 bp shortable) and correct exactly when shorting becomes possible
(H010/H011, placebo-confirmed). Prediction for future work: look for other mechanical barriers
(no perp/borrow, capital controls across venues, withdrawal/deposit frictions, lock-ups/unlocks).
* **H014 status 2026-11-29: INCONCLUSIVE — ill-posed at discovery; validation NOT spent.**
  τ_large undefined: in the joint per-day regression median b0(large) < 0 (BTC −3.6e-5), so the ratio
  explodes (mean τ_large 3.0; gap mean +2.3 vs median −0.4; only 495 valid days). Diagnostics (pooled,
  BTC 2020–21): large flow alone b0 +1.71 bp/std, B30 +1.31 (≈77% permanent); jointly with small flow
  b0 −0.21, B30 +0.21 (≈ 0); corr(small, large) 0.41. The strongly negative per-day joint means
  (−0.6/−0.7 bp) are an estimation artifact. **Methodological flaw:** aggTrade size ≠ taker order size
  (one sweeping order becomes several aggTrades), so size buckets do not separate trader types.
  Proposed H014b: reconstruct taker orders by grouping aggTrades with identical timestamp and side
  (raw retained: ETH 2018–24, BTC 2018–20 and 2023–24), then re-test with a non-ratio statistic.

## H014b — Information content of large vs small TAKER ORDERS (reconstructed) (registered 2026-11-29, before computation)

* **Order reconstruction:** aggTrades with identical transact timestamp (ms) and side = one taker order
  (feasibility, ETH 2020-03: 31% of aggTrades are in multi-fill groups, 91% of those span > 1 price level;
  ≥ $100k share of notional rises 0.6% → 2.0%). Buckets by ORDER notional: small < $10k, mid $10k–100k,
  large ≥ $100k.
* **Model (per asset-month, pooled):** r_t = a + Σ_bucket Σ_{k=0..30} b_{bucket,k}·Q_{bucket,t−k}, Q = signed
  order notional in $M per minute. b0 = immediate impact per $1M, B30 = cumulative; persistence
  π_bucket = B30/b0. Statistic: mean over asset-months of (π_large − π_small), NW t (lag 2).
* **Exclusion / well-posedness:** asset-months with b0 ≤ 0 for small or large are excluded; if > 20% are
  excluded in either partition → INCONCLUSIVE (ill-posed), registered now.
* **Two-sided:** discovery (ETH 2018–2022 + BTC 2018–2020; BTC 2021–22 raw was deleted) fixes the sign;
  **validation (BTC + ETH 2023–24) must show the same sign with t ≥ 1.65.** Secondary (descriptive):
  impact per $1M by bucket (square-root-law concavity), and π by vol regime.
* **H014b discovery (2026-11-29; ETH 2018–22 + BTC 2018–20, 96 asset-months, 5.2% excluded → well-posed):**
  π_small 0.60, π_mid 0.63, **π_large 0.79**; gap +0.19 (NW t 1.65), median +0.29, 76% of months > 0;
  BTC +0.18, ETH +0.20. Impact per $1M (b0): small 32 bp, mid 37, large 22 (concave). **Sign fixed: +**
  → validation (BTC + ETH 2023–24) must show gap > 0 with t ≥ 1.65.

---

# Long-horizon family (registered 2026-11-30, before any computation)

Common: daily 00:00 UTC spot prices from the full 588-symbol universe (`xs_panel.build(symbols="all")`),
point-in-time volume ranks, delisted coins included. Monthly rebalancing on the first day of each month,
executed at the NEXT day's price (1-day delay). Costs 15 bp/side (top-50), 30 bp/side (ranks 51–100).
Partitions: discovery 2018–2022 (effective start 2019-01 because 12-month lookbacks need history),
validation 2023–24. Holdout 2025-01..2026-10: eligible for this family with a recorded caveat — BTC/ETH
2025–26 paths were observed in HO1–HO5, the multi-coin long-horizon cross-section was not.
Power note recorded now: 24 validation months give low power; criteria below are set accordingly.

## H017 — Long-horizon time-series trend, multi-asset
* Universe: top-50 by 30d volume, age ≥ 365 days. Signal (fixed, no search): s_i = mean of sign(log return
  over L) for L ∈ {30, 90, 180, 365} days. Vol σ_i = 60-day daily std × √365.
* **Primary (long/flat):** w_i = max(s_i, 0) · (0.40/σ_i) / N. **Benchmark:** always-long w_i = (0.40/σ_i)/N
  (same vol scaling). Secondary: long/short w_i = s_i·(0.40/σ_i)/N; BTC-only 200-day-MA long/flat
  (descriptive).
* **Statistic:** α of strategy monthly net returns on benchmark monthly net returns (HAC lag 3), plus
  Sharpe and max drawdown of both.
* **Success (validation):** α > 0 AND strategy maxDD shallower than benchmark maxDD.
  **Falsified if** α ≤ 0 and drawdown not reduced.

## H018 — Cross-sectional 3–12-month momentum
* Universe: top-100 by volume, age ≥ 372 days. Signal: mean rank of log returns over (d−L−7, d−7],
  L ∈ {90, 180, 365}. Target: next-30-day log return, cross-sectionally demeaned (primary) and BTC-beta
  residual (secondary). Non-overlapping month-start dates.
* **Statistic:** mean monthly Fama–MacBeth slope on rank-centred signal, t (NW lag 1). Economic:
  top-minus-bottom quintile, equal weight, net of costs.
* **Two-sided:** discovery fixes the sign; **validation must show the same sign with t ≥ 1.65**.

## H019 — Drawdown and trend-state conditional returns (DESCRIPTIVE only, no confirmatory claim)
* For BTC, ETH and the equal-weight top-50: distribution of next 30/90/180-day returns conditional on
  drawdown from the running all-time high (buckets 0–20%, 20–50%, 50–80%, > 80%) and on price vs its
  200-day moving average. Reported with the number of independent episodes, not just observations.
* **H017 discovery (2019–22, 48 months):** long/flat SR 0.94 vs benchmark 0.74, maxDD −11% vs −47%, α +6.8%/yr
  (t 1.37); long/short α +10.6% (t 1.24); 2022 −8% vs −43%.
* **H018 discovery (33 months 2020–22):** slope −5.7% (t −2.43), residual −7.9% (t −3.04) → **sign fixed:
  negative (reversal)**; economic quintile spread (simple returns, net) +0.3%/month (t 0.07) — winners are
  more right-skewed, so the log-return reversal does not translate into an arithmetic long-short edge.
* **H017 validation:** INCONCLUSIVE (α −5.4%/yr; drawdown −14.7% vs −22.2%). **H018 validation: REPLICATED**
  (slope −5.5%, t −2.13).

## H018-S — Monthly long-losers / short-winners (3–12-month signal) (registered 2026-11-30, before holdout)
* Book: long bottom quintile, short top quintile of the H018 signal among top-100 coins, equal weight,
  monthly, net of 15/30 bp per side (E032 `spread_net` with the sign flipped). Caveat recorded: shortability
  of every top-quintile coin is assumed (most top-100 coins have perps; not verified coin-by-coin).
* **Holdout (2025-01..2026-10), single run:** H018 slope < 0 with t ≤ −1.65 (stat); H018-S mean monthly
  net spread (losers − winners) > 0 with annualized Sharpe ≥ 0.5 (economic). Falsified if slope ≥ 0.
* **H018 holdout: FALSIFIED** (slope +0.5%, t 0.15; 2025 +4.1%, 2026 −4.2%). H018-S fails (SR −0.03).

---

## H020 — Dead or dormant? Effects reactivate in a retail-leverage regime (registered 2026-11-30, before computation)

* **Regime indicator (fixed a priori, not tuned):** LEV_d = median across the original 87 USD-M perps of
  the trailing-7-day summed funding, annualized (×365/7), using settlements up to 00:00 UTC of day d.
  Binance's neutral funding is 0.01%/8h ≈ 11%/yr; **regime ON if LEV_d ≥ 15%/yr** (persistent excess
  long demand). Available from 2020-01.
* **Effects (each with its own registered statistic and direction):** H007 (X-sectional residual momentum,
  daily FM slope, +), H004 (funding crowding Q1−Q5 3-day spread, +), H002 (hourly multi-scale TSMOM slope,
  +; regime mapped to hours by day), H016 (tail funding spread, +).
* **Discovery (2020–2022):** report each effect in ON vs OFF days (HAC regression of the per-day statistic
  on the ON dummy). Dormancy theory predicts effects concentrated in ON.
* **Success (validation 2023–24):** for at least 2 of the 3 core effects (H007, H004, H002), the ON-regime
  effect has the registered sign, is ≥ one third of its overall discovery effect, has t ≥ 1.65, and exceeds
  its OFF-regime value. **Falsified ("dead")** if all three ON-regime validation effects are ≤ 0.
  INCONCLUSIVE if validation has < 60 ON days.
* **H020 discovery (2020-01..2022-12; ON 372 / OFF 717 days):** H004 ON +214 bp/3d (t 3.89) vs OFF +8 (t 0.28),
  diff t 3.38; H016 ON +210 (t 3.80) vs OFF ≈ 0, diff t 3.70; H007 ON +375 bp/7d (t 3.49) vs OFF +175 (t 1.82),
  diff t 1.43; H002 ON slope 0.134 (t 3.43) vs OFF 0.050 (t 1.88). Effects concentrated in the ON regime.
* **H020 validation: INCONCLUSIVE overall** (1/3 core). Effect-level: H007 ON +455 bp (t 2.75) vs OFF −67;
  H016 ON +113 (t 3.19) vs OFF −18; H004 and H002 fail.

## H021 — Regime-gated strategies (registered 2026-11-30, before any holdout read)

* **Specs (frozen):** H021a = E018 (H007-S beta-neutral perp book) with target weights multiplied by the
  E034 regime flag (LEV ≥ 15%/yr); H021b = E009 tail variant (H016 funding book, ranks 41–150) gated the
  same way. Costs and execution unchanged from E018/E009.
* **Provenance warning:** the gating idea was conceived after the H020 validation results, so 2020–24
  numbers are descriptive only: H021a SR 1.45 (2020–22) / 1.56 (2023–24); H021b SR 1.63 / 1.23.
* **Holdout (2025-01..2026-10), single run each:** success if base net SR ≥ 0.5, pessimistic net SR ≥ 0,
  and net return > 0. INCONCLUSIVE if the holdout has < 60 regime-ON days. Falsified if base net SR ≤ 0.
* **Holdout caveats recorded:** H007 coins' 2025–26 monthly returns were seen in aggregate via H018 (HO7);
  the funding family holdout was used for BTC/ETH carry (HO5) and listing events (HO6), not for tail
  cross-sectional funding.

---

## H022 — Long-side use of the short-sale constraint: avoid non-shortable recent winners (registered 2026-11-30, before computation)

* **Motivation:** E022 (discovery) — tail winners without a perp underperform the tail by −201 bp/7d; with a
  perp −12 bp. Shorting them is squeeze-prone (H009-S, H011-S); *avoiding* them requires no short.
* **Universe/baseline:** spot volume ranks 51–200 (full universe, point-in-time, age ≥ 60d); equal-weight
  basket rebalanced every Monday 00:00 UTC, executed at the next day's 00:00 price, held 7 days.
* **Filtered basket:** same, excluding coins that are in the top decile of the H007 composite AND have no
  Binance USD-M perp listed ≥ 30 days at the rebalance date.
* **Statistic:** weekly net return difference (filtered − baseline), costs 30 bp per side on weight
  changes for both baskets; NW t (lag 1). Prediction: positive.
* **Success (validation 2023–24):** mean weekly difference > 0 with t ≥ 1.65.
  **Falsified if** mean difference ≤ 0. Discovery 2019-06..2022-12 reported first.
* **H022 amendment (2026-11-30):** the first discovery run was dominated by token redenominations (COCOS
  2021-01 +161,800%/week, DREP 2021-03 +12,000%/week) bridged by a forward-fill. Weekly returns are now built
  from daily log returns with all 7 days traded (xs_panel integrity rules); coin-weeks across halts dropped.
  Applied to all partitions; criteria unchanged. The pre-fix discovery output is kept in git history.

---

## H023 — Insider/investor token unlocks depress prices (registered 2026-11-30, before any return computation)

* **Data:** DeFiLlama emission schedules (375 protocols, fetched 2026-11-30; manifest
  `data/manifests/defillama_emissions_2026-11-30.json`), mapped to Binance spot tickers (`src/data/unlocks.py`;
  ambiguous tickers dropped). **Caveat:** schedules are documented as of the fetch date; revisions after
  the event are possible (look-ahead risk), mitigated by using cliff dates, which are typically contractual.
* **Events (SELLER):** UTC day with cliff unlocks to insiders/privateSale ≥ 2% of documented unlocked supply on
  the prior day; coin traded on Binance spot ≥ 60 days before d0. Multiple events of a coin within 30 days:
  keep the first. **Control (OTHER):** cliff unlocks ≥ 2% to non-seller categories with seller share < 0.5%.
* **Mechanism:** recipients with low cost basis sell; anticipation and pre-hedging (shorting perps) move
  prices before the unlock. Miller angle: where a perp exists, pressure should appear earlier (hedging);
  where none exists, at or after the unlock.
* **Primary statistic:** mean CAR_mkt over [−30, +5] days (log return minus equal-weight top-200 universe),
  month-clustered t. Secondary: [−30, −1] vs [0, +30]; size buckets 2–5%, 5–20%, > 20%; shortable (perp listed
  ≥ 30d before d0) vs not; SELLER vs OTHER difference.
* **Success (validation, d0 2023-01..2024-11):** SELLER primary ≤ −2% with t ≤ −1.65 and SELLER more negative than
  OTHER. **Falsified if** SELLER primary ≥ 0. **Holdout (d0 2025-01..2026-09):** single run if validation
  succeeds, same thresholds. Discovery: d0 < 2022-12-01.
* **H023 discovery (d0 < 2022-12, n 109 SELLER / 70 OTHER):** SELLER CAR[−30,+5] −0.4% (t −0.11, median −4.4%);
  OTHER −5.8% (t −1.56). CAR[−5,+5]: SELLER −1.8% (t −1.23), OTHER −4.8% (t −2.74). SELLER not shortable −4.6%
  (t −2.41) vs shortable +2.1%; shortable post [0,+30] +4.7% (t 2.42). Means dominated by > 20% unlocks.

## H024 — Unlock-window dip, strongest where the coin cannot be shorted (registered 2026-11-30 from DISCOVERY only, before any validation read)
* **Events:** union of H023 SELLER and OTHER events (large cliff unlocks ≥ 2% of unlocked supply, same filters).
* **Primary:** mean CAR_mkt[−5, +5] < 0; success (validation) ≤ −1% with month-clustered t ≤ −1.65.
  Secondary: non-shortable mean CAR[−5,+5] more negative than shortable. Falsified if primary ≥ 0.
* **Holdout:** single run if validation succeeds (unlock family holdout unspent). Discovery pooled value is
  computed in the same E038 run outputs (events CSV) and reported with the validation result.
* **H023: INCONCLUSIVE** (validation t −1.49; insider unlocks not worse than others in holdout). **H024: REPLICATED in
  validation (marginal, t −1.652) and holdout (t −1.82).**

## H025 — Funding-settlement flow: prices drift against the paying side into each settlement (registered 2026-12-01, before any computation)

* **Mechanism (M1' barrier = the settlement clock):** at each funding settlement the side that pays (longs when
  funding > 0) has a reason to close just before and reopen just after; funding receivers have a reason to open
  just before. Both push the perp price against the paying side in the hour ending at settlement, with a
  partial reversal after. Arbitrage is limited because the edge is per-settlement, small and timing-specific.
* **Data:** Binance USDⓈ-M perps, 1h klines (perp last price) and actual funding settlement timestamps and
  rates (`data/processed`, `um_*_1h`, `um_*_funding`). Partitions: discovery 2020-01..2022-12, validation
  2023-01..2024-12, holdout 2025-01..2026-10 (single run, only if validation succeeds).
* **Universe at hour h:** perps with ≥ 30 days of klines, top-100 by trailing-30-day mean daily perp quote volume
  (through the previous UTC day), a known previous funding rate.
* **Signal:** f = most recent settled funding rate strictly before hour h, rescaled to per-8h
  (× 8 / interval). Primary regressor: cross-sectional rank of f (pct − 0.5) within the subset; secondary: raw f.
* **Hour types per perp (from its own settlement timestamps):** PRE = hour ending at a settlement; POST = hour
  starting at a settlement; OTHER = neither.
* **Statistic:** r = hourly log return, demeaned across the hour's universe. For each hour and type, the
  cross-sectional slope b = Σ x̃ r̃ / Σ x̃² (x̃ = demeaned rank within that subset; subsets with < 20 perps
  dropped). Daily D_pre(d) = mean b over PRE subsets of day d − mean b over OTHER subsets of day d; D_post likewise.
  **Primary:** mean D_pre < 0, Newey–West t (5 lags) on the daily series. This differences out the all-hours
  funding effect (H004 crowding reversal) and hour-of-day effects common to the cross-section.
* **Secondary:** D_post > 0 (reversal); raw-f version; 4h-interval perps in hours where 8h perps do not settle
  (natural experiment: within-hour PRE vs OTHER comparison); extreme deciles (top − bottom decile return,
  PRE minus OTHER, bp); BTC/ETH 1-minute profile around settlement (descriptive).
* **Discovery gate:** primary t ≤ −2.0 → validation. **Validation success:** mean D_pre < 0 with t ≤ −1.96;
  **falsified if** ≥ 0. **Holdout:** same rule, single run.
* **Economics (reported separately):** short top-decile / long bottom-decile f over the PRE hour (excess over
  the same spread in OTHER hours), gross bp per settlement, and break-even cost per side; funding received if
  held through settlement reported separately.
* **H025 discovery (E039, 2020-01..2022-12, 1,023 days, ~75 perps/hour): GATE FAILED → not supported; no
  validation spent.** Primary D_pre −1.6 bp per rank unit (NW t −1.27; raw-f t 0.23). The pre-settlement hour is
  not different from other hours once the all-hours funding effect (level −2.9 bp/h, H004) is removed. Secondary
  D_post +4.2 bp (t 2.94): high-funding perps do relatively better in the hour after settlement (relief), but the
  raw top−bottom decile spread in that hour is only +2.1 bp gross (pre hour −7.2 bp, break-even ≈ 1.8 bp/side).
  BTC/ETH 1-min profile (signed by previous funding): pre-60 min −1.9 / +0.1 bp, post-60 min +1.1 / +4.0 bp.
  4h-interval natural experiment: no data in discovery (n = 14). Effects are 1–4 bp: below trading costs.

## H026 — Expiry-window pressure reverses: fade the 07:00–08:00 UTC move on monthly expiry Fridays (registered 2026-12-01, before any computation)

* **Mechanism (M1' barrier = settlement averaging window):** monthly crypto derivatives (Deribit options and
  futures, Binance/OKX/Deribit quarterlies) settle at 08:00 UTC on the last Friday of the month against an index
  averaged over the preceding window (e.g. 07:30–08:00). Hedgers and cash-and-carry arbitrageurs unwind at the
  settlement price and must trade inside the window; participants with option exposure have incentives to push
  the index. The flow is price-insensitive and temporary, so the window move should partially reverse after 08:00.
* **Data:** Binance spot BTCUSDT and ETHUSDT 1-minute closes. Events: last Friday of each month (EXP).
  Control: every other Friday (CTRL). Discovery 2018-01..2022-12 (60 events), validation 2023-01..2024-12 (24),
  holdout 2025-01..2026-10 (22; single run, only if validation succeeds). Small samples: low power acknowledged.
* **Per coin-day:** w = log return 07:00→08:00 UTC; p = log return 08:00→10:00 UTC; σ = std of hourly log returns
  over the previous 30 days. Fade return s = −sign(w) · p / (σ√2). Event value = mean of BTC and ETH s.
* **Primary:** mean s(EXP) − mean s(CTRL) > 0, Welch t. **Discovery gate:** t ≥ 2.0 → validation.
  **Validation success:** difference > 0 with t ≥ 1.65 (one-sided); **falsified if** ≤ 0. Holdout same rule.
* **Secondary:** (a) quarterly expiries only (Mar/Jun/Sep/Dec); (b) directional: w on quarterly expiries vs CTRL,
  and its relation to the expiring Binance quarterly basis 7 days before expiry (prediction: positive basis →
  negative window return, as long-spot arbitrageurs sell); (c) |w|/σ on EXP vs CTRL (abnormal window activity);
  (d) CME window: same statistics for 15:00→16:00 London time with p over the next 2 hours (CME CF BRR settlement);
  (e) economics: fade trade in bp, gross and net of 2 × 5 bp per side (taker), break-even cost.
* **H026 discovery (E040, 60 expiry Fridays vs 201 other Fridays, 2018–2022): GATE FAILED → not supported; no
  validation spent.** Primary fade difference +0.23 σ (Welch t 1.15; gate t ≥ 2.0). Quarterly only +0.63 σ (t 1.71,
  n 20). Window activity |w|/σ 0.74 vs 0.63 (t 1.31). Descriptive economics: fading the 07–08 UTC move on expiry
  Fridays earned +31 bp gross over 2h (hit 70%) vs −1.6 bp on other Fridays — large but too noisy to separate
  from chance. CME 15–16 London window: +0.19 σ (t 1.39), fade +16 bp. Basis secondary: mean quarterly basis
  9.7%/yr 7d before expiry, corr(basis, window return) +0.18 (n 20) — opposite to the arbitrage-unwind sign.
  Computation note: three control Fridays with outage gaps (2018-01-05, 02-09, 10-19) are omitted in t-tests
  (`nan_policy="omit"`); means were already computed without them.

## H027 — Token-inflation factor: coins with high scheduled linear emissions underperform (registered 2026-12-01, before any computation)

* **Mechanism:** vesting recipients (team, investors, farming/ecosystem programmes) receive tokens continuously
  and sell a share; the schedule is public, but the flow is price-insensitive and persistent, and shorting
  small vesting coins is costly (M1' barrier). Distinct from H024 (cliff events).
* **Data:** DeFiLlama emission datasets (research snapshot 2026-11-30, `src/data/unlocks.py` ticker mapping),
  Binance spot daily panel (`xs_panel`, 588 symbols). Caveat: schedules as documented in 2026 (look-ahead risk).
* **Monthly rebalance** at 00:00 UTC on the first day of each month d. **Universe:** mapped coins in the
  xs_panel top-300 universe at d (age ≥ 60 days, volume-ranked), ≥ 15 coins per month (else month dropped).
* **Signal:** LIN(d) = scheduled linear (non-cliff) emissions over (d, d+30 days] / documented unlocked supply at d,
  where total emission = increase of the summed documented cumulative series and cliff tokens = cliff events
  dated in the window (LIN = total − cliff, floored at 0). Primary regressor: cross-sectional rank (pct − 0.5).
* **Return:** sum of daily log excess returns over (d, next month start] vs the equal-weight top-200 market (E038
  convention). **Exclusion (primary):** coin-months with an H024-sized cliff (≥ 2% of unlocked supply) dated in
  [d − 5 days, next month start + 5 days], so cliff dips cannot drive the result.
* **Primary statistic:** mean monthly cross-sectional slope of excess return on the demeaned LIN rank, Newey–West t
  (3 lags). Prediction < 0. **Discovery** (months 2018-01..2022-12): gate t ≤ −2.0 → validation.
  **Validation** (2023-01..2024-12): success mean < 0 with t ≤ −1.65; falsified if ≥ 0. **Holdout** (2025-01..
  2026-09): single run if validation succeeds; the unlock family already read 2025–26 returns of these coins, so
  the holdout is partly contaminated and a pass leads to a prospective test, not to REPLICATED alone.
* **Secondary:** total emission (linear + cliff) without the exclusion; top − bottom tercile excess return
  (bp/month); seller-category linear emissions only; economics: long bottom / short top tercile, equal weight,
  15 bp per side on turnover, net Sharpe; share of months with coins having LIN = 0.

## H028 — Betting against beta, strongest where leverage is unavailable (registered 2026-12-01, before any computation)

* **Mechanism (Frazzini–Pedersen leverage constraint; M1' barrier):** investors who cannot lever buy high-beta
  coins to get market exposure, overpricing them and flattening the security market line. A perp offers cheap
  leverage on that coin's market, so the tilt (and the anomaly) should be weaker among coins with a perp.
* **Data / universe:** xs_panel (588 symbols), monthly rebalance at 00:00 UTC on the first day of month d, top-200
  universe at d. Market = equal-weight top-200 daily log return.
* **Beta:** OLS slope of the coin's daily log return on the market over the previous 180 days (≥ 120
  observations), shrunk β = 0.6 β̂ + 0.4. **Return:** next-month log return (sum of daily log returns over
  (d, next month start], ≥ 80% coverage).
* **Primary:** BAB return = r_low/β_low − r_high/β_high, where low/high = bottom/top beta tercile (equal-weight mean
  return and mean β of each tercile); risk-free rate ignored (≤ 5%/yr, small next to the effect sizes expected).
  Mean monthly BAB > 0, Newey–West t (3 lags). **Discovery** (months 2018-07..2022-12): gate t ≥ 2.0.
  **Validation** (2023-01..2024-12): success t ≥ 1.65; falsified if mean ≤ 0. **Holdout** (2025-01..2026-09):
  single run if validation succeeds.
* **Secondary:** BAB within coins without a Binance perp at d vs coins with one (prediction: larger without);
  Fama–MacBeth slope of next-month return on β; unscaled low − high tercile return; economics: low-beta
  leg levered to β = 1 and high-beta leg shorted via perps only (shortable subset), 15 bp/side on turnover.
* **H028 discovery (E042, 49 months 2018-07..2022-12, ~107 coins/month): GATE FAILED → not supported; no
  validation spent.** BAB +2.03%/month (NW t 1.29, SR 0.75); unscaled low−high +2.03% (t 1.33; a coincidence, the
  two series correlate 0.78); Fama–MacBeth slope on β −7.4%/month (t −1.18) vs market −2.6%/month. The
  leverage-constraint split goes the wrong way: without perp +1.10% (t 0.82), with perp +2.82% (t 1.37). Shrunk
  betas cluster near 1 (cross-sectional range ≈ 0.7–1.4), limiting dispersion. Perp-only levered version net
  +2.7%/month, SR 0.81, worst month −31.5% (descriptive; 2021 contributes most).

## H029 — Volatility-managed crypto exposure (Moreira–Muir) (registered 2026-12-01, before any computation)

* **Mechanism:** volatility clusters strongly while expected returns do not rise proportionally, so scaling
  exposure by inverse recent variance raises the Sharpe ratio. Many holders cannot or do not rebalance on
  volatility (mandates, buy-and-hold retail).
* **Data:** Binance spot BTCUSDT (primary), ETHUSDT and the equal-weight xs_panel top-20 market (secondary);
  daily log returns from 00:00 UTC prices.
* **Construction:** weekly, at 00:00 UTC Monday: weight w = c / RV, RV = sum of squared daily log returns over the
  previous 30 days. Managed weekly return = w × next-week return. c is irrelevant for the test statistic.
* **Primary:** α from OLS of managed weekly return on unmanaged weekly return; α > 0 with HAC t (4 lags).
  **Discovery** (weeks 2018-01..2022-12): gate t ≥ 2.0. **Validation** (2023-01..2024-12): success t ≥ 1.65;
  falsified if α ≤ 0. **Holdout** (2025-01..2026-10): single run if validation succeeds.
* **Secondary:** ETH and top-20; Sharpe managed vs unmanaged; appraisal ratio; economics with a feasible c (set so
  the expanding-window mean weight is 1, using only past RV), weight cap 3, costs 5 bp per side on |Δw|, and
  BTC-perp funding paid on the part of the weight above 1.
* **H029 discovery (E043, 259 weeks 2018–2022): GATE FAILED → not supported; no validation spent.** α HAC t: BTC
  0.30, ETH 0.11, top-20 −0.41. Sharpe managed vs unmanaged: BTC 0.15 vs 0.06, ETH 0.11 vs 0.10, top-20 −0.46 vs
  −0.45. Feasible capped version net of costs and funding loses (BTC SR −0.25; drawdowns deeper than buy-and-hold
  in log terms). Crypto returns after calm periods are not higher per unit of variance than after turbulent ones.

## H030 — New spot listings underperform over their first 60 days (registered 2026-12-01, before any computation)

* **Mechanism:** a Binance spot listing concentrates attention and optimistic demand on a low-float token whose
  early holders (launchpool/airdrop recipients, investors) sell over the following weeks; where no perp exists the
  optimists set the price (Miller). Analogue of long-run IPO underperformance.
* **Events:** first-ever 1h kline of each non-stablecoin symbol in the 588-symbol spot universe (relaunches of an
  existing symbol excluded). Discovery: listings 2017-09..2022-10; validation 2023-01..2024-10; holdout
  2025-01..2026-08 (single run if validation succeeds).
* **Return:** daily log excess return vs the equal-weight top-200 market (E038 convention), from the 00:00 UTC
  price two days after the first kline day (d0+2, skipping listing-day turbulence) to d0+62. Events need ≥ 80%
  price coverage; events with any daily |log return| > 1.5 in the window are dropped as probable redenominations
  or data errors.
* **Primary:** mean CAR(d0+2, d0+62) < 0, month-clustered t (listing month). **Discovery gate:** t ≤ −2.0.
  **Validation success:** mean < 0 with t ≤ −1.65; falsified if ≥ 0.
* **Secondary:** no Binance perp at d0+2 vs perp available; terciles of scheduled emissions over the next 180
  days (DeFiLlama-mapped coins only); CAR(d0+2, d0+32) and (d0+32, d0+92); listing year; economics: short the
  perp vs market where one exists at entry, 15 bp per side plus actual funding.
* **H027 discovery (E041, 26 qualifying months 2020-11..2022-12, ~37 coins/month): GATE FAILED → not supported;
  no validation spent.** Primary LIN-rank slope −12 bp/month (NW t −0.04). Total emission (no exclusion) −61 bp
  (t −0.17); seller-linear +16 bp (t 0.03); top − bottom tercile −58 bp/month (t 0.23). Year means swing from
  +1,549 bp (2020, few coins) to −747 bp (2022). Scheduled vesting does not show up as a cross-sectional return
  factor in discovery; the supply effect found so far is confined to discrete cliff windows (H024).
* **H030 discovery (E044, 346 listings 2017-09..2022-10): GATE PASSED.** Primary CAR(d0+2, d0+62) −25.0% (month-
  clustered t −6.01, median −25.1%). Days +2..+32 −17.9% (t −4.6); +32..+92 −9.8% (t −4.8). No perp at entry
  −24.2% (t −6.0, n 322) vs perp −35.8% (t −3.0, n 24) — the Miller split does not hold. Scheduled-emission
  terciles (64 mapped coins): low +24.9%, mid −26.7%, high −47.0% (t −3.7). Perp-short economics (n 24, log basis):
  mean +35%, hit 83%, worst −89%, top-5 share 66%. Every listing year 2017–2022 negative.
* **Amendment A1 (2026-12-01, after discovery, BEFORE any validation read; primary and thresholds unchanged):**
  (1) Log CARs embed volatility drag (≈ σ²/2 per day, large for new coins), so validation and holdout also report
  the simple-return excess: coin simple return P(d0+62)/P(d0+2) − 1 minus the equal-weight top-200 market
  compounded daily (simple); and versus BTC. Discovery: −20.7% (t −2.56, median −25.5%, 78% of events below the
  market; 2019+ only −22.4%, t −2.67). (2) Known operationalisation caveat: for 2017–18 the first USDT kline can be
  a new USDT pair of a coin already trading on Binance against BTC (e.g. BNB, NEO, LTC); from 2019 Binance listings
  launch with USDT pairs. Reported as is; no events are removed. (3) Economics in validation use simple returns:
  short perp vs long market, net = market simple − coin simple − 2 × 15 bp + funding received.

## H031 — Stop-loss short of new listings (economic test of H030) (registered 2026-12-01, before any computation)

* **Question:** does a fixed stop on the short leg cut the right tail of H030 without destroying the drift?
* **Events:** E044 H030 events. Discovery: listings 2019-01..2022-10 (2017–18 excluded: USDT-pair artefact), spot
  prices as a short proxy (few perps existed). Validation: 2023-01..2024-10 listings with a perp at entry. The
  new-listing holdout is spent; a pass is carried forward prospectively (P007 ledger also records the stopped
  variant), not tested on 2025–26.
* **Trade:** at 00:00 UTC d0+2 short the coin and buy the equal-weight top-200 basket (simple, daily rebalanced).
  Stop: if any hourly high after entry reaches entry × (1 + S), cover at entry × (1 + S) × 1.01 (1% slippage) and
  close the basket at the next 00:00 UTC. Otherwise exit both legs at 00:00 UTC d0+62. Costs 2 × 15 bp; funding
  (validation only, perps) summed to the exit or stop time. **Primary S = 50%**; S ∈ {30%, 100%, none} reported.
* **Primary:** mean net per event with S = 50%, month-clustered t. **Discovery gate:** mean > 0 with t ≥ 2.0 and
  worst event ≥ −60%. **Validation success:** mean > 0 with t ≥ 1.65; falsified if mean ≤ 0.
* **Report:** stop-trigger rate, hit rate, median, worst, mean/sd per event, comparison with no stop.
* **H031 discovery (E045, 328 listings 2019-01..2022-10, spot proxy): GATE FAILED (narrowly) → not supported; no
  validation spent.** S = 50%: mean +10.2%/trade (t 1.98 vs 2.0 required), median +11.4%, hit 57%, worst −69%
  (limit −60%: the basket fell while the stopped coin was covered), stops fire on 45% of trades. No stop: mean
  +22.1% (t 2.64), median +26%, hit 78%, worst −1,447%. S = 30%: +10.5% (t 2.26), stop rate 57%. S = 100%
  (descriptive only, not the registered choice): +16.6% (t 3.01), hit 71%, worst −118%, stop rate 21%,
  mean/sd 0.24 vs 0.20 without a stop. Tight stops mostly lock in losses on coins that spike and then fall anyway.

## H032 — Perp-only new listings show the H030 drift (registered 2026-12-01, before any download of these perps)

* **Prediction from H030 in a fresh population:** new Binance USDⓈ-M perps for coins without a Binance spot market
  underperform the spot equal-weight top-200 market from d0+2 to d0+62 (d0 = first perp kline day). Same
  mechanism (attention at listing, low-float selling) without spot buyers; shorting is available from day one.
* **Population:** the 259 USDT perps in `data/manifests/um_perps_2026-12-01.json` → `crypto_perp_only` (S3 listing
  2026-12-01; tokenized stocks, ETFs, commodities, FX, indices and ambiguous names excluded by name before any
  data was fetched). Prices: perp 1h klines (00:00 UTC closes), funding files.
* **Return:** log excess CAR(d0+2, d0+62) vs the xs_panel spot market (E044 conventions, ≥ 80% coverage, events
  with any daily |log return| > 1.5 dropped); simple excess reported alongside (amendment A1 convention).
* **Tests:** H030's discovery already established the effect, so this population is tested directly on listings
  2023-01..2024-10 (validation): success mean < 0 with month-clustered t ≤ −1.65; falsified if ≥ 0. Listings ≤
  2022-10 reported descriptively. Holdout (listings 2025-01..2026-08): single run if validation succeeds.
* **Economics:** short perp vs long basket, simple returns, 2 × 15 bp, actual funding received; worst, hit, top-5.

## H033 — Retail crowd positioning is contrarian (registered 2026-12-01, before any computation)

* **Mechanism:** Binance's all-account long/short ratio (`ls_count`) measures how many accounts are net long:
  a retail-crowd sentiment gauge. When the crowd is unusually long relative to its own recent history, marginal
  buyers are exhausted and crowded longs are vulnerable, so the perp underperforms; top traders' position ratio
  (`top_ls_pos`) is the informed counterpart.
* **Data:** 5-min metrics of 22 large USDⓈ-M perps (`um_*_metrics`), perp 1h klines. Discovery 2022-01..2022-12,
  validation 2023-01..2024-12, holdout 2025-01..2026-10 (single run if validation succeeds).
* **Signal at 00:00 UTC day d:** z = (ls_count_d − mean of the previous 30 daily 00:00 values) / their std.
  **Target:** perp log return 00:00 d → 00:00 d+3, cross-sectionally demeaned (≥ 10 perps).
* **Primary:** daily cross-sectional slope of the target on the demeaned rank of z (pct − 0.5); mean < 0 with
  Newey–West t (5 lags). **Discovery gate:** t ≤ −2.0. **Validation:** t ≤ −1.65; falsified if mean ≥ 0.
* **Secondary:** top_ls_pos z (prediction > 0); smart-minus-crowd z(top_ls_pos) − z(ls_count) (> 0);
  taker_ls_vol z; 1-day target; economics: daily top-minus-bottom tercile book (short crowd-long tercile),
  3-day staggered, 5 bp per side.
* **H033 discovery (E047, 22 perps, 326 days of 2022): GATE FAILED → not supported; no validation spent.**
  ls_count z → 3-day return slope −29 bp (NW t −0.81); 1-day −13 bp (t −0.92). top_ls_pos has only 8 usable days
  at the 00:00 snapshot in 2022 (archive gaps), so the smart-minus-crowd secondary (t 2.19 on 8 days) is
  uninformative. taker_ls_vol z: −66 bp (t −2.39, 215 days) — one of several secondaries, exploratory only.
  Tercile crowd-contrarian book +14.8%/yr, Sharpe 0.49, max drawdown −32% (descriptive).

## H034 — Nominal-price (unit-bias) effect: very low-priced coins underperform (registered 2026-12-01, before any computation)
## H035 — Illiquidity premium (Amihud): illiquid coins outperform (registered 2026-12-01, before any computation)

* **Mechanisms:** H034 — retail "unit bias" (a coin at $0.0001 feels cheap and has "room to grow") attracts lottery
  demand that overprices low-priced coins. H035 — investors demand compensation for holding hard-to-trade coins.
* **Common design:** xs_panel (588 symbols), monthly rebalance at 00:00 UTC on the first day of month d, top-200
  universe at d; target = next-month log excess return vs the equal-weight top-200 market (sum of daily log excess
  returns over (d, next month start], ≥ 80% coverage). Primary statistic: mean monthly Fama–MacBeth slope of the
  target on the demeaned cross-sectional rank (pct − 0.5) of the characteristic; Newey–West t (3 lags).
* **H034 characteristic:** log of the USDT price at d. Prediction slope > 0.
* **H035 characteristic:** Amihud = mean over the previous 30 days of |daily return| / daily quote volume (USDT),
  days with volume > 0. Prediction slope > 0.
* **Gates:** discovery (months 2018-07..2022-12) t ≥ 2.0 → validation (2023-01..2024-12) success t ≥ 1.65,
  falsified if slope ≤ 0 → holdout (2025-01..2026-09) single run. Each hypothesis judged separately.
* **Secondary:** quintile spreads (top − bottom); H034 controlling for 30-day volume rank (two-regressor FM); H035
  controlling for log price; economics of quintile spread with 15 bp per side on turnover.
* **H034/H035 discovery (E048, 45 months with ≥ 20 coins, 2019–2022, ~118 coins/month): BOTH GATES FAILED → not
  supported; no validation spent.** H034 price-rank slope −0.44%/month (t −0.12; volume-controlled t −0.03;
  quintile spread t −0.04). H035 Amihud slope +0.53%/month (t 0.20; price-controlled t −0.22; quintile t 0.64).
  Year signs flip for both. Neither unit bias nor an illiquidity premium is visible in the Binance cross-section.

## H036 — Weekend moves of US-stock perps reverse when the stock market reopens (registered 2026-12-01, before any price data of these perps)

* **Mechanism (M1' barrier = market hours):** Binance perps on US stocks/ETFs trade 24/7, but the underlying and its
  arbitrage (stock, options, ETF creation) are closed from Friday 16:00 to Monday 09:30 New York time. Weekend perp
  prices are set by crypto-side flow without arbitrage, so weekend moves overshoot and partly reverse once the
  underlying reopens.
* **Population:** `us_equity_etf_perps` in `data/manifests/um_perps_2026-12-01.json` (US-listed stocks and ETFs by
  name; non-US, commodities, FX, indices, pre-IPO and ambiguous names excluded), 1h perp klines.
* **Per stock-weekend:** W = log P(Mon 09:00 NY) − log P(Fri 16:00 NY); M = log P(Mon 16:00 NY) − log P(Mon
  09:00 NY) (P = close of the 1h bar ending at that time; New York time incl. DST). Weekends whose Friday or Monday
  is an NYSE holiday are excluded (2026: Jan 19, Feb 16, Apr 3, May 25, Jul 3, Sep 7). Perps need ≥ 14 days of
  history at the Friday.
* **Partition:** all data are in the sealed holdout (stock perps start 2026-01) → this is a **single final test** on
  weekends 2026-01..2026-10 with no discovery phase; later weekends are prospective.
* **Primary:** pooled OLS slope of M on W, standard errors clustered by weekend. Success: slope < 0 with t ≤ −1.65;
  falsified if ≥ 0.
* **Secondary:** cross-sectional version (W and M demeaned within weekend); market component (weekend means);
  economics: at Monday 09:00 NY short the perps with W in the top third, long the bottom third, exit 16:00 NY,
  5 bp per side; hit rate and mean per weekend.
* **H036 single test (E049, 32 weekends, 129 US-stock perps): NOT SUPPORTED.** Pooled slope of the Monday-session
  return on the weekend move −0.025 (t −0.31); cross-sectional −0.026 (t −0.36); market component −0.35 (t −1.21,
  32 weekends). Weekend perp moves average 177 bp and persist into Monday. Plausible reason: US index futures reopen
  Sunday 18:00 New York, giving market makers a hedge for most of the weekend, so the barrier is narrower than assumed.

## H037 — BTC leads small alts by an hour (slow information diffusion) (registered 2026-12-01, before any computation)

* **Mechanism:** market-wide news is priced first in BTC (deepest market); thinly followed alts adjust with a lag
  because their market makers and traders update slowly (Lo–MacKinlay lead-lag; Hou 2007 diffusion). Limits to
  arbitrage: trading many small perps hourly is costly.
* **Data:** USDⓈ-M perp 1h klines (`um_*_1h`), BTCUSDT perp. Small-alt basket at hour h: perps ranked 51–200 by
  trailing-30-day perp quote volume (as of the previous UTC day, ≥ 30 days of history), equal weight; large-alt
  basket: ranks 2–50 (control).
* **Primary:** time-series OLS of small-alt basket log return in hour h+1 on BTC log return in hour h, controlling
  for the basket's own hour-h return: coefficient on BTC(h) > 0, Newey–West t (24 lags). **Discovery**
  2020-03..2022-12 gate t ≥ 2.0 → **validation** 2023-01..2024-12 success t ≥ 1.65 (falsified if ≤ 0) → holdout
  single run.
* **Secondary:** same for the large-alt basket (prediction: smaller); cross-sectional version (individual alt
  h+1 return on BTC(h) × its 60-day beta); economics: hold the small-alt basket in hour h+1 with sign of BTC(h)
  when |BTC(h)| > 1%, 5 bp per side, break-even cost.
* **H037 discovery (E050, 2020-03..2022-12, ~53 small alts/hour): GATE FAILED (wrong sign) → not supported; no
  validation spent.** Small-alt basket h+1 on BTC(h): −0.071 (NW t −2.70) with own lag +0.042 (t 1.77); large
  alts −0.055 (t −1.79). No hour-scale BTC→alt diffusion; the negative partial coefficient reflects the near-
  collinearity of BTC and alt baskets plus short-horizon reversal (cf. H003). Timing trade: 2.2 bp gross per trade,
  break-even 1.1 bp per side.

## H038 — Listings that pump most in their first two days fall most afterwards (registered 2026-12-01, before any computation)

* **Mechanism:** attention overshoot: the more listing-day enthusiasm pushes the price above the first trade, the
  more there is to unwind as early holders sell.
* **Events:** E044 H030 events (spot listings). P0 = open of the first 1h spot kline; pump = log P(d0+2) − log P0.
  Target: CAR(d0+2, d0+62) from E044 (log excess vs equal-weight top-200).
* **Primary:** OLS slope of CAR on the event's rank of pump (pct − 0.5) within the partition, standard errors
  clustered by listing month; prediction < 0. **Discovery** (listings 2019-01..2022-10; 2017–18 excluded as in
  H031): gate t ≤ −2.0. **Validation** (2023-01..2024-10): success t ≤ −1.65; falsified if ≥ 0. The listing holdout is
  spent: a pass is tracked prospectively in the P007 ledger (pump recorded at entry), not tested on 2025–26.
* **Secondary:** top vs bottom pump tercile CAR; simple-return version; with-perp subset.
* **H038 discovery (E051, 328 listings 2019-01..2022-10): GATE FAILED → not supported; no validation spent.** Slope of
  CAR on pump rank −7.0% (t −0.49); terciles low / mid / high pump −23.0% / −23.6% / −29.5%; median first-two-day
  pump +6.6%. The post-listing drift is broad-based, not concentrated in the listings that pumped most.

## H039 — Post-unlock rebound (registered 2026-12-01, before any computation of this window)

* **Mechanism:** the unlock-window dip (H024) is temporary price pressure from recipients selling and pre-hedging;
  once the supply is absorbed, prices recover.
* **Events:** H024 events (E038 `select`, SELLER ∪ OTHER), same partitions. **Primary:** mean CAR(d0+6, d0+35)
  > 0 (log excess vs equal-weight top-200, ≥ 80% coverage), month-clustered t. **Discovery** (d0 < 2022-12-01):
  gate t ≥ 2.0 → **validation** (2023-01..2024-11): success t ≥ 1.65, falsified if ≤ 0. The unlock-family holdout is
  spent: a pass becomes a prospective addition to P006, not a holdout test.
* **Secondary:** shortable vs not; SELLER vs OTHER; CAR(d0+6, d0+20).
* **H039 discovery (E052, 179 events d0 < 2022-12): GATE FAILED → not supported; no validation spent.** CAR(d0+6,
  d0+35) −0.26% (t −0.15, median −3.3%); (d0+6, d0+20) +0.03%; shortable +1.6% (t 0.58), not shortable −1.7%. The
  unlock dip does not revert within a month: it is a lasting repricing, not temporary price pressure.

## H040 — Listing-anniversary dip: standard 12-month vesting cliffs (registered 2026-12-01, before any computation)

* **Mechanism:** team and investor allocations commonly vest with a cliff 12 (or 6) months after the token
  generation event, which usually coincides with the exchange listing. Supply released at the anniversary should
  depress prices as in H024, without needing a documented schedule.
* **Events:** H030 spot listings (first-ever 1h spot kline, E044 universe) with d0 ≥ 2019-01-01 (2017–18 USDT-pair
  artefacts excluded). Window: CAR(d0+350, d0+380) (log excess vs equal-weight top-200, ≥ 80% coverage, events with
  a daily |log return| > 1.5 in the window dropped). Partition by the anniversary date d0+365: discovery < 2023-01,
  validation 2023-01..2024-12, holdout 2025-01..2026-10 (single run if validation succeeds; this window family is
  unread in every partition).
* **Primary:** mean CAR < 0, month-clustered t (anniversary month). Discovery gate t ≤ −2.0; validation success
  t ≤ −1.65, falsified if ≥ 0.
* **Secondary:** 6-month window CAR(d0+170, d0+200); placebo windows CAR(d0+290, d0+320) and (d0+410, d0+440);
  with-perp subset; economics: short perp vs market d0+350..d0+380, 2 × 15 bp, funding.
* **H040 discovery (E053, ~280 listings with anniversaries 2020–2022): GATE FAILED → not supported; no validation
  spent.** CAR(d0+350, d0+380) −0.91% (t −0.62); placebos (290–320) −1.8%, (410–440) +2.2%. Secondary 6-month window
  CAR(d0+170, d0+200) −5.3% (t −3.63, n 288) — exploratory; may be the continuing young-coin drift (see H040b).
  Exploration (discovery only, 316 listings): (140–170) −2.9% (t −1.5), (170–200) −5.0% (t −3.5), (200–230) −2.3%
  (t −1.8); 6-month excess over neighbours −2.5% (t −1.35) → no distinct 6-month cliff; young coins keep drifting
  down for months. Motivates H041.

## H041 — Coin-age factor: young coins underperform (registered 2026-12-01, from H030/H040 discovery evidence, before any age-factor computation)

* **Mechanism:** the post-listing drift (H030) continues for months (H040 exploration): young coins carry
  attention premia and continuous early-holder supply that decay with age.
* **Design:** xs_panel top-200 universe, monthly at 00:00 UTC on the first of month d; characteristic = log of
  days since the coin's first-ever Binance spot kline (listings before 2019 carry their 2017–18 USDT-pair date —
  a known understatement of age for old coins). Target: next-month log excess return vs the equal-weight top-200
  market (≥ 80% coverage). Primary: mean monthly FM slope on the demeaned rank of log age; prediction > 0 (older
  coins outperform); Newey–West t (3 lags).
* **Gates:** discovery (months 2019-07..2022-12) t ≥ 2.0 → validation (2023-01..2024-12) t ≥ 1.65, falsified if ≤ 0 →
  holdout (2025-01..2026-09) single run. Caveat: H030's holdout run read 2025–26 returns of new listings over
  d0+2..d0+92, so the age-factor holdout is partly contaminated; a holdout pass is reported with that caveat.
* **Secondary:** youngest vs oldest quintile spread; restricted to coins older than 120 days (does the effect
  outlast the H030 window?); economics of the quintile spread, 15 bp per side on turnover.
* **H041 discovery (E054, 42 months 2019-07..2022-12, ~147 coins/month): GATE PASSED.** Age-rank slope +6.19%/month
  (NW t 3.83); coins older than 120 days +5.83% (t 3.51); oldest − youngest quintile +3.96%/month (t 2.75), net of
  turnover costs +3.84%, Sharpe 1.03; yearly slopes 2019 +6.6, 2020 +5.1, 2021 +5.7, 2022 +7.5%.

## H041b — The age effect is not beta (registered 2026-12-01, robustness of H041, before computation)

* Two-regressor monthly FM: next-month excess return on demeaned ranks of log age and of 180-day market beta
  (E042 definition, shrunk). **Criterion:** the age coefficient stays > 0 with NW t ≥ 2.0 in discovery and ≥ 1.65 in
  validation; otherwise H041 is reclassified as "explained by beta". Holdout not used (spent). Also report the
  age slope within up-market and down-market months (EW market next-month return > 0 vs ≤ 0).
* **H041b result (E055): PASSED — the age effect is not beta.** Age coefficient controlling for 180-day beta:
  discovery +6.68%/month (t 4.36), validation +4.57% (t 2.20); beta coefficient −3.5% (t −1.3) / +3.5% (t 1.8). Mean
  monthly corr(age, beta) −0.05 / −0.31. Up vs down market months (age alone): discovery +4.6% (19) / +6.8% (23);
  validation −2.9% (11) / +9.0% (13) — in 2023–24 the factor acted partly as a defensive tilt. (Sample requires ≥ 120
  beta observations, so age-alone values differ slightly from E054.)

## H042 — Supply overhang: coins with more supply still locked underperform (and explain the age effect) (registered 2026-12-01, before computation)

* **Mechanism:** the share of eventual supply not yet unlocked is a stock measure of future selling (unlike H027's
  30-day flow). If young coins underperform because of overhang, overhang should predict returns and absorb age.
* **Data:** DeFiLlama documented cumulative unlocked supply (research snapshot; `build_supply`), overhang(d) =
  1 − cum(d) / cum(last documented date). Universe/target as H041 (top-200, next-month log excess return), mapped
  coins only (≥ 15 per month).
* **Primary:** FM slope of the target on the demeaned rank of overhang < 0, NW t (3 lags). **Discovery**
  (2020-07..2022-12): gate t ≤ −2.0 → validation (2023–24) t ≤ −1.65; holdout single run if validation passes.
* **Secondary:** joint FM with age (does overhang absorb age within mapped coins?); age slope within mapped coins.
* **H042 discovery (E056, 26 months, ~41 mapped coins/month): GATE FAILED → not supported; no validation spent.**
  Overhang slope −2.3%/month (t −0.69); mean overhang 39%; corr(overhang, log age) −0.49. Joint FM: overhang +0.7%
  (t 0.28), age +5.7% (t 1.98); age alone within mapped coins +5.3% (t 1.50). Documented supply overhang does not
  explain the age effect; the age mechanism is more likely attention/holder-composition than scheduled supply.

## H041c — The age effect survives size and past-return controls (registered 2026-12-01, robustness of H041, before computation)

* Monthly FM of next-month excess return on demeaned ranks of: log age, 30-day mean quote volume (size proxy), past
  1-month return, past 6-month return (skipping the last month). **Criterion:** age coefficient > 0 with NW t ≥ 2.0
  (discovery 2019-07..2022-12) and ≥ 1.65 (validation 2023–24); otherwise H041 is reported as subsumed. Holdout spent.
* **H041c result (E057): PASSED.** With size (30-day volume), 1-month and 6-month (skip-1) past excess returns as
  controls, the age coefficient is +7.25%/month (t 3.62) in discovery and +4.32% (t 2.04) in validation (alone: +6.14%
  t 3.69 / +3.47% t 1.61 on this sample). Controls: size −6.5% (t −2.15) / −0.5% (t −0.4); r1 +0.8% / −3.1% (t −1.86);
  r6 +1.7% / −1.2%. Age is not a proxy for size, momentum or short-term reversal.

## H043 — Attention spikes: coins whose trading volume jumped underperform next month (registered 2026-12-01, before computation)

* **Mechanism:** attention-driven buying (retail) raises prices temporarily and pulls volume up; as attention fades
  the premium decays (Barber–Odean attention; same family as the listing and age effects).
* **Design:** H041 universe/target (top-200, next-month log excess return, ≥ 80% coverage). Characteristic: abnormal
  volume = log(mean daily quote volume over the last 30 days / mean over days 31–180 before d); ≥ 120 days of
  history. **Primary:** FM slope on its demeaned rank < 0, NW t (3 lags). Controls in a secondary FM: log age and the
  past 1-month return (an attention spike usually comes with a price spike).
* **Gates:** discovery (2019-07..2022-12) t ≤ −2.0 → validation (2023–24) t ≤ −1.65 (falsified if ≥ 0) → holdout single run.
* **H043 discovery (E058, 42 months, ~131 coins/month): GATE FAILED → not supported; no validation spent.** Abnormal-
  volume slope −1.2%/month (t −0.68); with age and 1-month return controls −2.1% (t −1.16) while age stays +6.2%
  (t 3.77). Volume spikes carry no reliable information beyond age.

## H044 — Listing waves predict weak altcoin returns (registered 2026-12-01, before computation)

* **Mechanism:** new tokens absorb speculative capital and attention and add supply; heavy listing activity marks
  periods when token issuers time hot demand (equity analogue: issuance waves precede low returns).
* **Signal at month start d:** L(d) = log(1 + number of new Binance spot listings — first-ever spot klines in the
  588-symbol universe — in the 90 days before d) minus its mean over the 12 previous month-starts (detrended for
  Binance's growth). Listings before 2019 are not counted (2017–18 USDT-pair artefacts), so d starts 2020-04.
* **Target:** next-month log return of the equal-weight top-200 market minus BTC (alt-vs-BTC). Secondary: EW market
  raw return.
* **Primary:** OLS slope of target on L, Newey–West t (3 lags); prediction < 0. **Discovery** 2020-04..2022-12 gate
  t ≤ −2.0 → validation 2023–24 t ≤ −1.65 (falsified if ≥ 0) → holdout single run. Small samples (33 / 24 / 21
  months): low power acknowledged.
* **H044 discovery (E059, 33 months 2020-04..2022-12, mean 23 listings per 90 days): GATE FAILED → not supported.**
  Alt-vs-BTC slope −5.8% per unit of detrended log listings (t −1.04, R² 0.03); EW market +3.4% (t 0.61).

## H045 — Net taker buying predicts next-month returns (order-imbalance persistence) (registered 2026-12-01, before computation)

* **Mechanism:** aggressive (taker) order imbalance reflects informed or persistent demand that is not fully priced
  within the month (Chordia–Subrahmanyam; H014b found large taker orders informed on BTC/ETH).
* **Design:** H041 universe/target (top-200 spot, next-month log excess return, ≥ 80% coverage). Characteristic:
  taker-buy share over the previous 30 days = Σ taker_buy_quote / Σ quote_volume (spot 1h klines, ≥ 20 days).
  **Primary:** FM slope on its demeaned rank > 0, NW t (3 lags). Secondary: controlling for age and past 1-month
  return (imbalance co-moves with returns).
* **Gates:** discovery 2019-07..2022-12 t ≥ 2.0 → validation 2023–24 t ≥ 1.65 (falsified if ≤ 0) → holdout single run.
* **H045 discovery (E060, 42 months, ~147 coins/month): GATE FAILED (narrowly) → not supported.** Taker-buy-share
  slope +2.45%/month (t 1.87 vs 2.0); with age and 1-month return controls +1.05% (t 0.72) while age stays +6.2%
  (t 3.79). Order imbalance adds little beyond age.

## H046 — BTC variance risk premium predicts BTC returns (registered 2026-12-01, before downloading the BVOL series beyond one sample day)

* **Mechanism:** the gap between option-implied and realized variance is compensation for bearing variance and
  crash risk; when it is high, risk-bearing capacity is scarce and expected returns are high (Bollerslev–Tauchen–Zhou
  2009 for equities). Option sellers are few in crypto (barrier: margin and tail risk).
* **Data:** Binance BTC volatility index (BVOLIndex, per-second, data/option/daily, from 2023-06-20); BTCUSDT spot.
  No discovery period exists (index starts mid-2023), so — like H032 — the first test is on validation data with a
  literature-based prediction; holdout single run if it passes.
* **Weekly, Monday 00:00 UTC:** VRP = (BVOL/100)² − RV, RV = 365 × mean of squared daily BTC log returns over the
  previous 30 days. Target: BTC log return over the next 7 days.
* **Primary:** OLS slope of target on VRP > 0, Newey–West t (4 lags). **Validation** (weeks 2023-07..2024-12): success
  t ≥ 1.65, falsified if ≤ 0 → **holdout** (2025-01..2026-10) single run.
* **Secondary:** BVOL² alone; RV alone; 30-day horizon (daily observations, NW 30 lags); timing book (long BTC when VRP
  above its trailing 52-week median, else flat) vs buy-and-hold, 5 bp per side.
* **H046 validation (E061): NOT SUPPORTED; holdout not run.** Weekly slope of BTC 7-day return on VRP 0.054 (t 0.71);
  mean VRP 0.10 (implied variance above realized on average: a premium exists, but its level does not time BTC).

## H047 — Turn-of-month effect in BTC (registered 2026-12-01, before computation)

* **Mechanism:** recurring purchases (salary-funded dollar-cost averaging, fund subscriptions) arrive around the
  turn of the month (equity analogue: Ariel 1987, Lakonishok–Smidt 1988).
* **Data:** BTCUSDT spot daily log returns (00:00 UTC). TOM day = the last calendar day of a month and the first three
  days of the next (return of day t = 00:00 t → 00:00 t+1).
* **Primary:** mean daily return on TOM days minus other days > 0; Welch t on daily returns. **Discovery** 2017-09..2022-12
  gate t ≥ 2.0 → validation 2023–24 t ≥ 1.65 (falsified if ≤ 0) → holdout single run.
* **Secondary:** ETH, equal-weight top-200; economics: long BTC on TOM days only (≈ 13% of days), 5 bp per side.
* **H047 discovery (E062, 2017-09..2022-12): GATE PASSED.** BTC TOM +50.2 bp/day vs −0.5 bp (Welch t 2.10, 256 TOM days);
  ETH +81.1 vs −6.0 (t 2.75); top-200 +59.3 vs −16.3 (t 2.66). TOM-only BTC +22.9%/yr (Sharpe 0.94) vs buy-and-hold
  +22.4%/yr with 13% of days invested.
* **H047 validation (E062): FALSIFIED** — the sign reversed (BTC TOM −31 bp/day vs +32 bp, t −2.54). A discovery-period
  calendar pattern with t 2.1 did not survive; consistent with noise in a single-asset calendar test.

## H041d — The age effect within the top-50 liquid coins (registered 2026-12-01, robustness of H041, before computation)

* Same as H041 (E054) with the universe restricted to the xs_panel top-50 by 30-day volume. **Criterion:** age FM slope
  > 0 with t ≥ 2.0 (discovery) and ≥ 1.65 (validation); otherwise the effect is reported as confined to smaller coins.
  Quintile spread reported. Holdout spent.
* **H041d result (E063): PASSED — stronger among liquid coins.** Top-50 universe (~49 coins/month): age slope +7.93%/month
  (t 2.53) in discovery, +8.12% (t 2.98) in validation; oldest − youngest quintile (≈ 10 coins each) +7.15% (t 2.68) /
  +6.84% (t 2.86).

## H048 — Idiosyncratic-volatility (lottery) effect, and whether it explains age (registered 2026-12-01, before computation)

* **Mechanism:** investors with lottery preferences overpay for coins with high idiosyncratic volatility (Ang et al.
  2006; Bali–Cakici–Whitelaw 2011), so high-IVOL coins underperform. Young coins are more volatile; if IVOL absorbs
  age, the age effect is a lottery effect.
* **Design:** H041 universe/target. IVOL = std of residuals of the coin's daily log return on the equal-weight market
  over the previous 30 days (≥ 20 days). **Primary:** FM slope on demeaned IVOL rank < 0, NW t (3 lags).
  **Gates:** discovery 2019-07..2022-12 t ≤ −2.0 → validation 2023–24 t ≤ −1.65 → holdout single run.
* **Secondary (mechanism):** joint FM with log age (reported in every partition run); MAX (largest daily return in the
  previous 30 days) in place of IVOL.
* **H048 discovery (E064, 42 months): GATE PASSED.** IVOL slope −6.66%/month (t −3.39); MAX −7.00% (t −3.23). Joint with
  age: IVOL −5.53% (t −2.76) and age +4.47% (t 2.76); MAX −6.11% (t −2.73) and age +5.33% (t 3.36). Mean corr(IVOL, log age)
  −0.26: the lottery effect and the age effect are distinct.

## H048b — The IVOL effect within the top-50 liquid coins, and an age+IVOL composite (registered 2026-12-01, robustness of H048, before computation)

* (1) H048 restricted to the top-50 by 30-day volume: IVOL slope < 0 with t ≤ −2.0 (discovery) and ≤ −1.65 (validation).
  (2) Composite score = mean of the demeaned ranks of log age and −IVOL; report its quintile spread (net of 15 bp per
  side on turnover) next to the single-factor spreads, top-200 universe. Descriptive for (2). Holdout spent.
* **H048b result (E065): PASSED.** Top-50 IVOL slope −9.56%/month (t −3.25) discovery, −7.91% (t −3.46) validation.
  Quintile spreads net of costs (discovery / validation): age +3.84% (SR 1.03) / +2.96% (SR 1.03); low IVOL +4.57%
  (SR 1.25) / +4.90% (SR 1.82); age + low-IVOL composite +6.39% (SR 1.63, worst −24%) / +4.46% (SR 1.55, worst −14%).

## H049 — Realized-skewness (lottery) effect from hourly returns (registered 2026-12-01, before computation)

* **Mechanism:** investors who like lottery payoffs overpay for coins whose returns are positively skewed, so high
  realized-skewness coins underperform (Amaya, Christoffersen, Jacobs & Vasquez 2015, intraday realized skewness).
  IVOL and MAX (H048) capture the size of the swings; skewness captures their asymmetry.
* **Design:** H041 universe/target (top-200, next-month log excess return over the EW market, ≥ 80% coverage).
  RSKEW = sample skewness of the coin's hourly log returns over the 30 days before the month start (≥ 500 hourly
  returns). **Primary:** FM slope on demeaned RSKEW rank < 0, NW t (3 lags).
  **Gates:** discovery 2019-07..2022-12 t ≤ −2.0 → validation 2023–24 t ≤ −1.65 → holdout single run.
* **Secondary (reported in every partition):** joint FM with IVOL (H048 definition) and log age; realized kurtosis
  of hourly returns; top-minus-bottom quintile spread net of 15 bp per side on turnover.
* Note: the IVOL/MAX holdout is spent; the H049 holdout, if reached, tests the skewness statistic only.
* **H049 discovery (E066, 42 months): REJECTED at discovery** (gate t ≤ −2.0 not met; validation not spent). RSKEW slope
  −3.26%/month (t −1.49); by year 2019 −12.1, 2020 −3.6, 2021 +1.6, 2022 −3.3. Joint with IVOL: RSKEW +1.25% (t 0.47),
  IVOL −7.18% (t −2.85); with IVOL and age: RSKEW +1.76% (t 0.70). Realized kurtosis +2.33% (t 1.18). Low-minus-high skew
  quintile +1.41%/month (t 0.70), net Sharpe 0.25. The lottery effect lives in the size of swings (IVOL/MAX), not their asymmetry.

## H050 — Monthly funding level: coins whose perp longs pay the most underperform next month (registered 2026-12-01, before computation)

* **Mechanism:** a persistently high funding rate means leveraged longs pay up to hold the coin, i.e. speculative
  demand that the perp basis does not fully arbitrage away; that demand is a monthly-horizon form of the lottery /
  retail-speculation overpricing behind H041/H048. Distinct from H004 (24-hour funding, 3-day horizon, dead after 2021).
* **Design:** H041 universe/target restricted to coins with a USDⓈ-M perp (`spot_perp_map`) listed ≥ 30 days before the
  month start. FUND = mean funding rate per 8 hours (funding events in the 30 days before the month start, rates
  rescaled by interval/8). **Primary:** FM slope on demeaned FUND rank < 0, NW t (3 lags).
  **Gates:** discovery 2020-03..2022-12 t ≤ −2.0 → validation 2023–24 t ≤ −1.65.
  **No holdout:** the funding-family holdout was spent in HO5; if validation passes, H050 goes to a prospective paper book.
* **Secondary:** joint FM with IVOL and log age; carry-inclusive perp book — long the lowest-FUND quintile, short the
  highest, monthly, simple price returns plus funding received/paid over the month, net of 15 bp per side on turnover.
* **H050 discovery (E067, 34 months, 87 perp-listed coins/month): REJECTED at discovery** (validation not spent). FUND slope
  −1.33%/month (t −0.80); 2020 −3.6, 2021 −1.2, 2022 +0.2. Joint with IVOL and age: FUND −0.86% (t −0.55). Carry book
  (long low-, short high-funding quintile on perps): price −0.49%/month, funding +1.77%, net +0.92% (t 0.31, SR 0.15, worst −85%).
  Observation (not a test): inside this perp-listed subset IVOL is weak (−2.14%, t −0.86) while age holds (+4.41%, t 1.76),
  consistent with M1' — overpricing is smaller where shorting is possible.

## H051 — Are the IVOL and age factors concentrated in coins that cannot be shorted? (registered 2026-12-01, before computation)

* **Motivation:** M1' (overpricing survives where arbitrage is mechanically blocked) and the E067 observation that IVOL was
  weak inside the perp-listed subset. If the factors live in non-shortable coins, their short legs cannot be traded and
  the exploitable version is the shortable-only book.
* **Design:** H041/H048 universe and target, discovery 2019-07..2022-12 and validation 2023–24 (both factor holdouts are
  spent, so this is descriptive-confirmatory on validation only). SHORTABLE at month start d = a USDⓈ-M perp
  (`spot_perp_map`) whose first 1h bar is ≥ 30 days before d (data available through 2024 only in `data/processed`).
  **Prediction:** IVOL slope (and the −age slope) is more negative in the non-shortable group. **Statistic:** monthly
  FM slope on demeaned ranks computed within each group (≥ 20 coins); difference non-shortable − shortable, NW t (3 lags);
  confirmed if validation difference < 0 with t ≤ −1.65 for IVOL.
* **Economics (reported in both partitions):** IVOL, age and composite quintile books formed **within shortable coins only**,
  perp price returns plus funding, net of 15 bp per side on turnover.
* **H051 result (E068): NOT CONFIRMED.** IVOL slope non-shortable − shortable: discovery −1.01% (t −0.25), validation
  **+1.02% (t 0.27)**; age +3.81% (t 0.89) / −1.57% (t −0.39). In validation the IVOL slope is strong *inside* the shortable
  group (−4.44%, t −3.99; non-shortable −3.83%, t −0.92). Shortable-only perp books (simple price + funding, net):
  low IVOL −4.89%/month (SR −0.63, worst −113%) / **+1.93% (SR 0.43)**; old age −4.62% / +0.40%; composite −2.45% / +1.79%
  (SR 0.34). These are far below the log-return quintile spreads reported for H041/H048 → amendment A2.

## A2 — Factor-book economics must use simple returns (registered 2026-12-01, before any recomputation)

* **Problem found (E068):** every H041/H048 "net quintile spread / Sharpe" (E054, E057, E063, E065, F032 synthesis) was
  computed from summed daily **log** excess returns. A long-short book earns simple returns; log returns subtract ≈ σ²/2,
  so a high-volatility short leg looks worse in logs than in money. The FM slopes remain valid *statistical* tests of
  log-return predictability, but the economic numbers are overstated by an unknown amount.
* **Recomputation (frozen now, E069):** spot prices at 00:00 UTC, simple return P[next month start]/P[month start] − 1 per
  coin (same 80%-coverage filter; a coin with no price at the month end keeps its last price), equal-weight quintiles,
  15 bp per side on turnover; age (long old / short young), IVOL (long low / short high), composite (mean rank of log age
  and −IVOL). Top-200 and top-50 universes, discovery and validation. Report mean, NW t, Sharpe, worst month, and the
  same spreads in log returns from the same rows for comparison; also the market-relative simple FM slope.
  **No holdout re-read**: holdout economics in simple returns are left to the P008–P010 paper books (which already
  use simple returns). Claims in FINDINGS / RESEARCH_STATE / report are corrected to whatever E069 shows.

## H052 — Tail-robust use of the age + low-IVOL composite: long-only tilt and inverse-volatility long-short (registered 2026-12-01, before computation)

* **Motivation (F034):** the composite's equal-weight long-short book is erased by rare explosions in its short leg. Two
  implementations avoid or shrink that tail: (1) hold only the long leg against the market — a spot-only investor who
  avoids young, volatile coins; (2) a long-short book with inverse-volatility weights inside each leg.
* **Disclosure:** E069 printed the long-leg and short-leg mean simple returns (composite long 8.16% / 7.47% per month in
  2019–22 / 2023–24); the equal-weight universe mean and everything below were not computed.
* **Design (E070):** E069 rows (top-200, simple returns, composite = mean rank of log age and −IVOL). **Primary:** long-only
  tilt alpha = mean simple return of the top composite quintile − mean simple return of all coins in the universe that
  month, net of 15 bp per side on the long leg's turnover; NW t (3 lags). **Gates:** discovery 2019-07..2022-12 mean > 0 &
  t ≥ 2.0 → validation 2023–24 t ≥ 1.65. Holdouts of both factor families are spent → prospective only.
* **Secondary:** inverse-vol long-short (weights ∝ 1 / 30-day daily-return std within each leg, each leg sums to 1, net
  of turnover); bottom-quintile minus universe (where the effect sits); same for the top-50 universe.
* **A2 data fix (2026-12-01, found by E070's universe mean of +32%/month):** the raw ratio P[month end]/P[month start]
  spans token redenominations — COCOS 2021-01 (×1,710) and SUN 2021-06 (−99.9%) — which the daily return panel already
  skips. E069's simple return is changed to compound the panel's daily returns (expm1 of the summed log returns over the
  month); only these 2 of 6,158 discovery coin-months change by more than 1%. E069 and E070 are rerun with the fix; the
  first E069 numbers stay in git history (commit 198c331) and the F034 figures are replaced by the corrected run.
* **A2 rerun with the fix:** quintile books unchanged (neither coin-month sat in a traded quintile); simple-return FM slopes
  (top-200, disc. / val.): age +4.66% (t 1.68) / +1.70% (t 0.48); low IVOL +1.04% (t 0.39) / +5.46% (t 1.75); composite
  +3.67% (t 1.43) / +4.18% (t 1.14).
* **H052 discovery (E070, 42 months): REJECTED at discovery.** Long-only composite tilt vs the EW universe +1.07%/month net
  (t 0.88, SR 0.35, median +2.98%); validation (descriptive) +1.92% (t 0.92, SR 0.64). Inverse-vol long-short +2.18% (t 0.96,
  SR 0.41) / +1.84% (t 0.50). Bottom quintile − universe −1.00% / −0.53%. Top-50: tilt +1.54% / +0.82%; inverse-vol −1.72% /
  +1.15%. Neither design turns the log-return regularity into a statistically reliable simple-return edge in 2019–24.

## H053 — The lottery/age books pay in money only outside retail-leverage regimes (registered 2026-12-01, before computation)

* **Mechanism:** the short leg (young, volatile coins) explodes when leveraged retail demand is hot; those explosions erase
  the books' mean in simple returns (F034). In calm-leverage regimes the typical-coin underperformance should be collectable.
  Consistent with, but not tested on, the 2025–26 holdout (0% leverage-regime days, strongest log-return slopes).
* **Design (E071):** E069 rows and books (top-200, simple returns, equal-weight quintiles, 15 bp per side; composite = mean
  rank of log age and −IVOL). Regime at formation date d: H020 indicator LEV_d (E034 `regime`, median annualised 7-day
  funding of the original perps); ON if LEV_d ≥ 15%/yr, else OFF. **Primary:** composite book net return in OFF months,
  mean > 0 with NW t ≥ 2.0 in discovery (2020-02..2022-12) → t ≥ 1.65 in validation 2023–24.
  **Secondary:** ON-month mean (predicted lower than OFF), age and IVOL books by regime, the gated book (OFF months only,
  cash otherwise) Sharpe. Holdouts are spent → prospective tracking through P008–P010 plus the regime log (P005).
* **H053 discovery (E071, 35 months, 13 ON): REJECTED at discovery.** Composite book in OFF months −0.14%/month (t −0.05,
  median +1.2%); ON −0.48%; gated Sharpe −0.03. Age: OFF +1.86% (t 0.66), ON −4.22%; gated SR 0.42. Low IVOL: OFF −1.54%,
  **ON −9.00% (t −3.28)** — the volatile short leg does explode in leverage regimes, but calm months do not pay reliably
  either. Line closed: no tested implementation turns the age/IVOL regularities into a significant simple-return edge in
  2019–24; P008–P010 remain the forward check.

## H054 — BTC implied variance exceeds the variance that follows (short-variance premium) (registered 2026-12-01, before computation)

* **Mechanism:** option buyers (hedgers, leveraged speculators wanting convexity) outnumber option sellers, who face margin
  and crash risk; implied variance therefore exceeds subsequently realized variance on average (Carr–Wu 2009 for equities).
  Exploitable in principle by selling 30-day variance (option strips or delta-hedged straddles); a risk premium with
  crash exposure, not a free lunch.
* **Disclosure:** E061 printed the mean of BVOL² minus *trailing* 30-day realized variance in validation (0.10). The forward
  (ex-post) premium below has not been computed.
* **Design (E072):** daily dates d at 00:00 UTC. VRP_fwd(d) = (BVOL_d/100)² − (365/30) Σ_{i=1..30} r²_{d+i}, r = daily BTCUSDT
  log return (E061 price convention). **Primary:** mean VRP_fwd > 0, Newey–West t (30 lags). **Validation** (d in
  2023-07-01..2024-11-30, forward windows inside 2023–24; no discovery period exists): t ≥ 1.65, falsified if mean ≤ 0
  → **holdout** (d in 2025-01-01..2026-09-30) single run with the same criterion.
* **Secondary:** premium in volatility points (BVOL − 100·√RV_fwd); share of days with VRP_fwd > 0; non-overlapping monthly
  sample (month starts): mean, Sharpe of the short-variance payoff, worst month; premium conditional on BVOL above/below its
  trailing 90-day median. Trading costs of options are not in the data: the premium is compared with, not net of, costs.
* **H054 validation (E072, 514 days 2023-07..2024-11): PASS → holdout.** Mean VRP_fwd 0.080 (NW t 3.42); implied variance
  0.320 vs forward realized 0.240; median 0.106; 75.7% of days positive; +8.4 volatility points on average (median +11.1).
  Month-start sample (17): mean 0.069, short-variance Sharpe 1.92, worst −0.216, 76% positive. Premium larger when BVOL is
  above its 90-day median (0.120 vs 0.033).
* **H054 holdout (E072, 617 days 2025-01..2026-09, single run): NOT REPLICATED at the registered threshold.** Mean VRP_fwd
  +0.036 (NW t **1.47** < 1.65); implied 0.226 vs realized 0.189; median +0.076; 71.6% of days positive; +5.5 volatility
  points (median +9.7). Month-start sample (20): mean +0.030, Sharpe 0.74, **worst −0.419**, 65% positive. Premium almost
  entirely in high-BVOL periods (0.090 vs 0.009). Reading: implied volatility is usually above what follows, but the
  short-variance payoff's crash months make the mean statistically fragile — a risk premium, not a reliable inefficiency.
  Holdout spent for the BVOL family.

## H055 — Pre-FOMC drift in crypto (registered 2026-12-01, before any computation on these dates)

* **Mechanism:** Lucca & Moench (2015) find that US equities rise in the 24 hours before scheduled FOMC statements, a
  premium for resolving macro uncertainty. Crypto is now traded as a macro risk asset by the same institutions; if the
  premium is about resolving risk-asset uncertainty it should appear in BTC too.
* **Data:** scheduled FOMC statement days from federalreserve.gov (`data/manifests/fomc_statement_dates.json`, unscheduled
  2020 statements excluded), statement time 14:00 America/New_York (18:00 or 19:00 UTC); BTCUSDT 1h spot bars.
* **Event window:** BTC log return over (T−24h, T], T = statement time. **Control windows:** the same 24-hour window ending at
  the same UTC hour on every other day of the partition, excluding days within ±2 days of any statement (scheduled or not).
* **Primary:** mean(event) − mean(control) > 0, Welch t. **Gates:** discovery (statements 2017-09..2022-12, 41 events)
  t ≥ 2.0 → validation (2023–24, 16) t ≥ 1.65 → holdout (2025-01..2026-10, 15) single run.
* **Secondary:** post-statement window (T, T+24h]; ETHUSDT; equal-weight top-50 (xs_panel universe) pre-window; share of
  positive events; sizing — a long-BTC-only-in-event-windows book, 5 bp per side.
* **H055 discovery (E073, 42 statements 2017-09..2022-12): gate NOT met → rejected at discovery** (validation not spent for
  H055). BTC pre-window +108 bp vs control +3 bp: diff +106 bp, Welch t **1.76** (< 2.0), 62% positive. Post-window +41 bp
  (t 0.55). ETH pre +130 bp (t 1.85, 71% positive); equal-weight top-50 pre +135 bp (t 2.13, 71% positive). Event-only long
  BTC +7.7%/yr (log, net 5 bp per side).

## H055b — Pre-FOMC drift in the equal-weight top-50 crypto basket (registered 2026-12-01, POST-HOC from H055 discovery secondaries)

* **Disclosure:** selected after seeing H055's discovery output, where the top-50 basket was the one series to clear t 2.0
  (BTC 1.76, ETH 1.85). Three series were looked at; this one was chosen because it passed. Validation and holdout data of
  the FOMC windows are untouched. Evidence class is capped at REPLICATED-with-selection-caveat even if both pass.
* **Statistic:** E073 `top50_ew_pre` unchanged (equal-weight mean of top-50 log returns over (T−24h, T] minus the same on
  control days, Welch t). **Validation** 2023–24 (16 statements): diff > 0 and t ≥ 1.65; falsified if diff ≤ 0 →
  **holdout** 2025-01..2026-10 (15) single run, same criterion. BTC and ETH reported alongside, no gate.
* **H055b validation (E073, 16 statements 2023–24): FALSIFIED** (diff ≤ 0). Top-50 pre-window −35 bp vs control +5 bp:
  diff −40 bp (t −0.54), 25% positive. BTC −10 bp (t −0.19); ETH +11 bp (t 0.18); BTC post −51 bp. The 2017–22 pre-FOMC
  drift did not persist; holdout not run (FOMC windows remain unread for 2025–26).

## H056 — Leverage build-up: fast growth in BTC perp open interest predicts weak BTC returns (registered 2026-12-01, before computation)

* **Mechanism:** open interest measured in coins (not dollars, so price moves do not drive it) grows when new leveraged
  positions are opened. Rapid build-ups are mostly leveraged longs chasing; they create fragility (liquidation cascades) and
  exhaust marginal buyers, so subsequent returns are low. Analogue of margin-debt growth predicting equity returns.
* **Data:** `um_BTCUSDT_metrics` (5-min OI in BTC, from 2020-09), BTCUSDT spot 1h (E061 00:00 price convention).
* **Signal at 00:00 UTC day d:** G = log OI_d − log OI_{d−30} (OI = last 5-min value at or before d).
  **Target:** BTC log return d → d+30. **Primary:** OLS slope of target on G < 0, Newey–West t (30 lags), daily observations.
  **Gates:** discovery (d 2020-10-01..2022-12-01) t ≤ −2.0 → validation (d 2023-01..2024-12-01) t ≤ −1.65 → holdout
  (d 2025-01..2026-09-30) single run. The positioning-metrics holdout is unspent (H033 failed discovery).
* **Secondary:** 7-day horizon; simple-return target; ETH (metrics from 2021-12); timing book — long BTC when G is below its
  trailing 365-day median, else flat, weekly decisions, 5 bp per side, vs buy-and-hold.
* **H056 discovery (E074, 793 days): REJECTED at discovery.** BTC 30-day slope −0.167 (NW t −1.21, R² 0.02); 7-day −0.031
  (t −0.90); simple −0.210 (t −1.36). ETH (337 days from 2022-01) **+0.466 (t 1.82)** — opposite sign. Timing book (long BTC
  when OI growth below its 1-year median) −9.6%/yr vs buy-and-hold +21.7%. Holdout not read.

## H057 — Intraday return periodicity in the cross-section (Heston–Korajczyk–Sadka) (registered 2026-12-01, before computation)

* **Mechanism:** recurring trading at the same clock time (index/basket rebalancing, regional sessions, bots on fixed
  schedules) creates persistent order imbalance at the same hour each day, so a coin's relative return in hour h repeats on
  later days (Heston, Korajczyk & Sadka 2010, US equities). Distinct from H001 (one-day lag, time series, reversal sign).
* **Design (E075):** top-50 universe (xs_panel, membership of the previous 00:00 UTC), hourly spot log returns.
  S_{i,t} = mean of r_{i,t−24k}, k = 1..20 (≥ 15 available). Each hour: slope of the cross-sectionally demeaned return on the
  demeaned rank of S (pct − 0.5), ≥ 30 coins. **Primary:** mean hourly slope > 0, Newey–West t (24 lags).
  **Gates:** discovery 2019-07..2022-12 t ≥ 2.0 → validation 2023–24 t ≥ 1.65 → holdout 2025-01..2026-10 single run.
* **Secondary:** k = 2..20 only (drops the H001 lag); top-minus-bottom decile spread in bp per hour vs a taker round trip;
  by year. Prior: likely statistically real and too small to trade at taker cost.
* **H057 discovery (E075, 30,661 hours, 48 coins/hour): GATE PASSED.** Mean hourly slope +1.77 bp (NW t 4.22); k = 2..20
  +3.40 bp (t 8.03) — the one-day lag works against it, as in H001; top-minus-bottom decile +1.77 bp/hour (t 2.83). By year
  2019 +3.5, 2020 +1.0, 2021 +2.4, 2022 +1.0 bp (the "2023" key is the single 2023-01-01 00:00 bar at the window edge).
  Economically tiny: a taker round trip costs ≈ 10–20 bp.
* **H057 validation (E075, 17,542 hours): NOT REPLICATED** (t < 1.65). Mean slope +0.42 bp (t 0.89); k = 2..20 +0.92 bp
  (t 1.94, secondary); decile spread +0.24 bp/hour (t 0.36); 2023 +0.67, 2024 +0.18 bp. (The "2025" key is the last 2024 hour,
  whose close is stamped 2025-01-01 00:00; processed data only.) Like most hourly regularities, real in 2019–22 and faded since.
  Holdout not run.

## H058 — Order-book depth imbalance predicts next-hour perp returns (registered 2026-12-01, before downloading any depth data beyond one sample day)

* **Mechanism:** resting limit orders near the mid reveal latent demand; when bid depth within 1% exceeds ask depth, buyers'
  patience and sellers' scarcity push the price up over the next hour (Cao, Hansch & Wang 2009; Cont, Kukanov & Stoikov 2014
  for order-flow imbalance). Competing view: depth is cheap to post and cancel (spoofing), so it carries no information.
* **Data (new type):** Binance USDⓈ-M `bookDepth` daily files (snapshots about every 30 s of cumulative notional within
  ±1..5% of mid), BTCUSDT and ETHUSDT perps. Coverage starts 2023-01-01, so **no discovery period exists** (as H046/H054):
  the first test is a registered validation run on 2023-01-01..2024-12-31. One sample file (BTCUSDT 2023-01-01) was opened to
  read the format; nothing was computed.
* **Design (E076):** hour h = [h, h+1h). I1_h = mean over snapshots with timestamp in [h+50 min, h+60 min) of
  (B1 − A1)/(B1 + A1), B1/A1 = notional at −1% / +1%. z_h = (I1_h − mean)/std of I1 over the previous 720 hours (≥ 500).
  Target: perp log return from the close of hour h to the close of hour h+1 (um 1h klines). **Primary:** per symbol OLS slope of
  the return on z, Newey–West t (24 lags). **Validation pass:** both slopes > 0 and mean of the two t ≥ 2.0; falsified if both
  slopes ≤ 0. Pass → **holdout** (2025-01..2026-10) single run with the same criterion.
* **Economics (A2, simple returns):** per symbol, position sign(z_h) when |z_h| > 1, else flat; held over hour h+1; 5 bp per side
  on |Δposition|. ECONOMICALLY VIABLE only if mean net per hour > 0 with t ≥ 2.0 (validation) — reported separately.
* **Secondary:** 4-hour and 24-hour horizons; ±5% imbalance; raw (unstandardized) I1; slope controlling for the hour-h return;
  by year.
* **H058 validation (E076, 2023–24, ≈ 16,800 hours per coin): NOT PASSED** (both slopes > 0 but mean t 1.42 < 2.0; not
  falsified). BTC +0.73 bp per 1-s.d. of z (NW t 1.76), ETH +0.54 bp (t 1.08). With the hour-h return as a control the slope
  vanishes (BTC +0.15, t 0.31; ETH −0.05, t −0.10): the imbalance mostly mirrors the last hour's move (corr −0.40 to −0.44)
  plus short-term reversal. ±5% imbalance: BTC t 2.67, ETH t 0.54 (secondary). 4h/24h horizons insignificant. By year: 2024
  stronger (BTC t 1.73, ETH t 2.09), 2023 flat/negative. Economics: gross +1.3 / +0.5 bp per active hour vs 5 bp per side →
  net −114% / −141% per year (Sharpe ≈ −4). Holdout not run.

## H059 — Capacity of the new-listing perp short (P007) from real order-book depth (registered 2026-12-01, design study, before downloading depth data)

* **Question:** P007's historical per-event edge (validation mean +2.7%, median +27%; holdout mean +11.6%) assumes 15 bp per
  side. How large can a position be before market impact eats it? Implementation study on **validation data only** (no holdout
  depth is read); it sets a sizing cap, not a pass/fail on the edge.
* **Events:** E044 validation events with a perp (n 61): entry 00:00 UTC on d0+2 (sell the perp → bid depth), exit 00:00 UTC on
  d0+62 (buy → ask depth). Depth = median over snapshots in the first hour of the entry / exit day of the cumulative notional at
  ±1..5% (`bookDepth` of the perp symbol from the spot→perp map).
* **Impact model (E077):** cumulative depth curve D(x), x = 0..5%, D(0) = 0, linear between published points; a market order of
  notional Q sweeps to x* with D(x*) = Q; average slippage = x* − (1/Q)∫₀^{x*} D(x)dx. Q > D(5%) = infeasible. Static book, single
  sweep (conservative: ignores refill and order splitting).
* **Outputs:** for Q ∈ {$10k, 25k, 50k, 100k, 250k, 500k, 1M}: share of events feasible on both sides, mean / median round-trip
  slippage, mean / median net per event after slippage (E044 `short_net` minus slippage), mean dollar P&L per event.
* **Frozen definition:** practical per-event capacity = the largest Q in the grid with ≥ 90% of events feasible and mean
  round-trip slippage ≤ 100 bp. Reported in PROSPECTIVE P007 as a sizing note; P007's scoring rule is unchanged.
* **H059 result (E077, validation events, 58 of 61 with depth on both days):** median notional within 1% of mid at entry
  **$321k on the bid** (10th percentile $138k; within 5% $1.50M); $400k on the ask at exit. Round-trip market-impact slippage
  (static book, single sweep), mean / median: $10k 3 / 3 bp; $25k 9 / 7 bp; $50k 17 / 13 bp; **$100k 34 / 26 bp**;
  $250k 84 / 63 bp (98% feasible); $500k 137 / 125 bp (81% feasible); $1M 213 / 193 bp (50% feasible).
  **Practical capacity (frozen definition) = $250k per event.** Edge after slippage (same 58 events, no-impact mean +0.96%,
  median +26.2%): mean +0.62% at $100k, −0.77% at $250k; medians stay ≈ +24–26%. (Means at $500k+ use feasible events only.)
  Reading: liquidity is not the binding constraint up to ≈ $100k per event; the thin, squeeze-dominated mean is. Sizing note
  for P007: ≤ $100k per event keeps impact ≤ ≈ 35 bp round trip.

## H060 — Funding gap between Binance coin-margined and USDT-margined perps (segmented margin pools) (registered 2026-12-01, before downloading coin-margined data)

* **Mechanism:** the same coin trades as a USDT-margined linear perp (speculators posting stablecoins) and a coin-margined
  inverse perp (coin holders, miners and hedgers posting the coin). The two margin pools are segmented, so leveraged long
  demand can push USDT-perp funding above coin-perp funding for long stretches. A delta-neutral pair (short the USDT perp,
  long the coin perp when the trailing gap is positive, the reverse when negative) collects the gap.
* **Data (new type):** Binance COIN-M `fundingRate` monthly files (archive starts 2022-07) and 1h klines of every `XXXUSD_PERP`
  with a matching USDⓈ-M `XXXUSDT` perp; USDⓈ-M funding already processed. Discovery is short: **2022-07..2022-12**.
* **Design (E078):** per coin, daily funding sums F_um(d), F_cm(d) (UTC days); gap g(d) = F_um − F_cm. Weekly decisions on
  Mondays 00:00 UTC: position = sign of the mean gap over the previous 7 days (+1 = short USDT perp / long coin perp); held 7
  days. Pair P&L per unit notional per leg = side × [Σ g over the week + (r_cm − r_um)], r = simple close-to-close returns of the
  two perps over the week (captures basis changes); costs 5 bp per side per leg on entries, exits and flips (a flip = 4 legs).
  Collateral effects of the inverse contract are ignored (stated limitation). Equal-weight book across coins each week (≥ 5).
* **Primary (economic):** mean weekly net book P&L > 0 with Newey–West t (4 lags) ≥ 2.0 in discovery → validation 2023–24 with
  t ≥ 1.65. The carry family's holdout is spent (HO5), so success leads to a prospective paper book, not a holdout run.
* **Secondary:** BTC and ETH alone; gross vs net; mean absolute gap (annualized); share of weeks where the sign persists;
  always-short-USDT-perp static version; by year.
* **H060 discovery (E078, 2022-07..12, 48 coins, 25 weeks): REJECTED at discovery.** Book −0.63 bp/week (NW t −0.37). Gross
  +6.55 bp/week (funding part +7.21, basis part −0.61) is eaten by flips (32% of coin-weeks flip; 20 bp per flip). Mean
  |gap| 7.2%/yr; sign persists week to week 67% of the time. BTC −0.4 bp (gap +1.7%/yr), ETH −2.6 bp (+3.2%/yr).
  Secondary: the static "short USDT perp / long coin perp" pair lost −5.96 bp/week (t −3.20): across coins, coin-margined
  funding exceeded USDT-margined funding by 4.6%/yr in H2 2022. Data note: the coin-margined archive drops records at month
  ends; the first print (daily sums, those weeks skipped, 19 weeks) gave −0.29 bp (t −0.14); the registered result above uses
  per-payment rates × 24/interval averaged per day (fix made before any validation data was read). Validation not run.

## H060b — Static "long USDT perp / short coin perp" funding pair (registered 2026-12-01, POST-HOC from H060 discovery secondary)

* **Disclosure:** chosen after seeing the H060 discovery static result (−5.96 bp/week for the opposite side, t −3.20, H2 2022
  only, a bear market). Mechanism offered after the fact: coin holders who cannot or will not sell (miners, long-term holders)
  hedge by shorting coin-margined perps, so coin-perp shorts pay more than USDT-perp shorts.
* **Design (E078, same code):** equal-weight across coins each week (≥ 5), long the USDT perp and short the coin-margined perp
  of each coin, weekly P&L = −(gap + r_cm − r_um), entered once (20 bp round trip charged once per coin on entry/exit, i.e.
  negligible per week); **validation 2023-01..2024-12 single run: mean weekly P&L > 0 with NW t ≥ 1.65**; falsified if ≤ 0.
  Carry-family holdout is spent → a pass leads to a prospective paper book.
* **H060b validation (E078 weeks file, 104 weeks, 44 coins/week): NOT REPLICATED** (t < 1.65). Mean +17.8 bp/week (NW t
  1.12; amortized entry/exit cost included), 52% of weeks positive, worst week −424 bp. The funding part is only +2.0 bp/week
  (≈ 1%/yr); +16.0 bp/week is the basis term (coin-perp minus USDT-perp price changes of illiquid alt contracts), i.e. noise,
  not carry. BTC −0.2 bp, ETH −1.0 bp/week. 2023 +14.8 (t 1.14), 2024 +20.8 (t 0.72). For reference, H060's dynamic book in
  validation (not a registered test; H060 stopped at discovery): +1.6 bp/week (t 0.13); BTC −9.9 and ETH −9.6 bp/week (flip
  costs exceed a gap of 0.1–0.5%/yr). Reading: Binance's two margin pools are well arbitraged; the funding gap is ≈ 1–5%/yr
  in absolute size and flips sign too often to collect.

## H061 — Stablecoin net issuance predicts BTC returns (liquidity inflow) (registered 2026-12-01, before downloading the supply series; one request printed the first two USDT records of 2017-11 to check the format)

* **Mechanism:** new stablecoins are minted when fiat enters the crypto system to buy coins; the minted dollars are spent on
  BTC and alts over the following days, so supply growth leads prices (dry powder). Competing evidence: Griffin & Shams (2020)
  find Tether issuance *followed* BTC declines in 2017–18 and was associated with subsequent rises (support buying). Either
  way the prediction is a positive slope of future returns on recent issuance; the competing story adds that issuance follows
  past drops (controlled in a secondary).
* **Data (new type):** DefiLlama public stablecoin history (`stablecoins.llama.fi/stablecoincharts/all`, total circulating
  USD of all USD-pegged stablecoins, daily from 2017-11; USDT id 1 and USDC id 2 for secondaries). Stored with provenance;
  split at 2024-12-31 / 2026-10-31 like price data. To avoid timestamp look-ahead the signal is lagged one extra day.
* **Design (E079):** S(d) = total circulating on DefiLlama date d. G7(d) = log S(d−1) − log S(d−8). Target: BTCUSDT spot log
  return from 00:00 UTC d to d+7 (E061 price convention). **Primary:** non-overlapping Mondays, OLS slope of the target on G7,
  Newey–West t (4 lags). **Gates:** discovery 2018-01-01..2022-12-26 slope > 0 and t ≥ 2.0 → validation 2023-01..2024-12
  t ≥ 1.65 → holdout 2025-01..2026-10 single run (stablecoin-flow family is new; its holdout is unspent).
* **Economics (A2):** timing book long BTC when G7 is above its trailing 52-week median, else flat; weekly; 5 bp per side;
  simple returns; vs buy-and-hold (Sharpe and annual return).
* **Secondary:** control for the previous 7-day BTC return; USDT only, USDC only; the equal-weight top-50 basket as target;
  30-day growth G30 → next 30 days; by year.
* **H061 discovery (E079, 260 Mondays 2018-01..2022-12): REJECTED at discovery (wrong sign).** Slope −0.019 (NW t −1.86;
  −69 bp per 1-s.d. of G7). With the past-7-day BTC return as control −0.017 (t −1.58). USDT only −0.015 (t −1.22), USDC only
  −0.000 (t −0.41); top-50 EW basket −0.046 (t −2.85); G30 → 30 days −0.017 (t −0.81). By year: 2018 t −1.94, 2019 −0.50,
  2020 +0.86, 2021 +0.33, 2022 −0.57 — no year supports the positive prediction. Timing book +24.1%/yr (Sharpe 0.52) vs
  buy-and-hold +44.1% (0.64). Data caveat: the aggregate DefiLlama series has coverage jumps in 2018 (weekly log changes from
  −1.38 to +5.61 as stablecoins enter the tracker), so G7's 2018 values are partly artifacts; the USDT-only series and the
  2019–22 years give the same answer. Implementation note: discovery Mondays end 2022-12-19 (not 12-26 as registered) so
  that targets do not cross into 2023. Validation and holdout not run.

## H062 — Cost of harvesting BTC's variance premium from Binance option quotes (registered 2026-12-01, design study, before downloading option quotes; one file, 2023-07-03, was opened to read the format)

* **Question:** F035 found implied (BVOL) above forward realized volatility by +8.4 vol points in validation and +5.5 in the
  holdout, but option costs were unknown. Binance's `EOHSummary` archive (hourly best bid/ask, IVs, greeks per BTC option)
  exists only for 2023-05-18..2023-10-23 (147 days, validation period). Implementation study; no pass/fail on the premium.
* **Design (E080):** each day at hour 00 UTC, options with 20–40 days to expiry, |delta| 0.40–0.60, bid > 0 and ask > 0, vega > 0.
  Half-spread in vol points = (ask − bid) / 2 / vega (Binance vega is per 1 vol point). Taker fee 0.03% of the index notional per
  option, capped at 10% of the option price, in vol points = fee / vega. **Entry cost of a short straddle held to expiry**
  (vol points) = median half-spread + fee (one side; expiry settles at the index, exercise fee ignored). **Delta-hedging cost**
  (approximation): daily rebalancing on the perp at 5 bp per side, |Δdelta| per day ≈ straddle gamma × S × σ_daily × 0.8,
  summed over 30 days, divided by straddle vega. Daily medians, then the median and interquartile range over days.
* **Frozen output:** net premium = gross premium (F035: +8.4 validation, +5.5 holdout vol points) − (entry cost + hedging cost).
  Classified "costs absorb most of the premium" if total cost ≥ 50% of the validation premium (≥ 4.2 vol points), else "premium
  survives costs at retail taker rates". Median IV-quote spread also reported as a share of the option premium.
* **H062 result (E080, 109 of 147 days with qualifying 20–40-day ATM options; ≈ 3 options/day; ATM IV median 37.8%):**
  half-spread **0.50** vol points (IQR 0.33–0.91; 2.7% of the option price), taker fee 0.27, entry cost 0.77 (IQR 0.61–1.19);
  approximate daily delta-hedging 0.80 (IQR 0.67–0.99); **total 1.63 vol points** (IQR 1.37–2.09). Net premium ≈ +6.8 vol
  points (validation) and +3.9 (holdout). **Classification (frozen): premium survives costs at retail taker rates.**
  Caveats: five calm months of 2023 only; thin quote sample; constant-gamma hedging approximation; the crash exposure and the
  holdout's statistical weakness (t 1.47) are unchanged — costs are not the obstacle, tail risk is. → prospective P011.

## H063 — ETH implied variance exceeds the variance that follows (replication of H054 on ETH) (registered 2026-12-01, before downloading the ETH volatility index)

* **Mechanism:** as H054 (option buyers' demand for convexity, sellers' crash risk). An independent second asset tests
  whether F035 is a property of crypto options or a BTC-specific accident.
* **Data:** Binance `ETHBVOLUSDT` BVOLIndex daily files, 2023-06-20..2024-12-31 only (00:00 UTC value, as
  `scripts/acquire_bvol.py`). The BVOL family's holdout is spent (H054), so no 2025–26 ETH index file is downloaded.
* **Design (E081 = E072 with ETH):** VRP_fwd(d) = (ETHBVOL_d/100)² − 365 × mean of r²_{d+1..d+30}, r = ETHUSDT daily log return.
  **Validation** (d in 2023-07-01..2024-11-30): mean VRP_fwd > 0 with Newey–West t (30 lags) ≥ 1.65; falsified if ≤ 0.
  Secondary as H054 (vol points, share positive, month-start Sharpe and worst month, high/low-IV split), plus the ETH−BTC
  difference in premium. A pass extends prospective P011 to ETH (P012); no holdout run.
* **H063 validation (E081, 514 days 2023-07..2024-11): PASS.** Mean VRP_fwd **0.058 (NW t 2.19)**; implied 0.395 vs forward
  realized 0.337; median 0.065; 66.5% of days positive; +6.0 volatility points (median +6.7) vs BTC's +8.4. Month-start sample
  (17): mean 0.054, Sharpe 1.03, worst −0.451, 76% positive. Larger when ETHBVOL is above its 90-day median (0.071 vs 0.037).
  The premium is a property of crypto options generally, with the same crash-month exposure. → prospective P012 (no holdout).

## H064 — Alt-season persistence: the altcoin basket's trend against BTC continues (registered 2026-12-01, before computation)

* **Mechanism:** retail capital rotates slowly between BTC and altcoins (narratives, exchange-listing waves, leverage on alts);
  rotation is gradual, so the equal-weight altcoin basket's performance against BTC over the past month persists into the next.
  Distinct from coin-level momentum (H007/H018): this is a single time series of alts-vs-BTC.
* **Design (E082):** xs_panel top-50 (membership at d−1, BTC excluded), daily EW log return a(d) minus BTC log return b(d);
  spread s(d) = a − b. Signal X(d) = Σ s over d−27..d (28 days to d, prices at 00:00 UTC). Target Y(d) = Σ s over d+1..d+28.
  **Primary:** Mondays, OLS slope of Y on X, Newey–West t (8 lags). **Gates:** discovery 2019-07-01..2022-12-05 slope > 0 and
  t ≥ 2.0 → validation 2023-01..2024-12-02 t ≥ 1.65 → holdout 2025-01..2026-10 single run (family unspent).
* **Economics (A2):** weekly-rebalanced position ±1 (long the EW basket / short BTC if X > 0, the reverse if X < 0), held one week;
  simple returns: basket = mean simple daily return compounded over the week, BTC simple; costs 15 bp per side on the basket and
  5 bp on BTC per flip (charged 2 × (15 + 5) bp per sign change). Report net annual return, Sharpe, worst month.
* **Secondary:** 7-day and 90-day lookbacks; top-50 vs top-200 basket; by year; the unconditional drift of s.
* **H064 discovery (E082, 179 Mondays 2019-07..2022-11): REJECTED at discovery.** Top-50 slope +0.033 (NW t 0.34, R² 0.001);
  7-day lookback t 0.42, 90-day t −0.38. Top-200 basket +0.155 (t 1.23). By year (top-50): 2019 t 3.70, 2020 0.01, 2021 −1.15,
  2022 −0.61 — only 2019 shows persistence. Weekly ±1 book: +38%/yr (t 1.26, Sharpe 0.64, worst month −36%); top-200 +60%/yr
  (t 1.61). Drift of the log spread: top-50 alts −81%/yr against BTC (log; daily-rebalanced EW basket, mostly volatility drag).
  Implementation note: discovery Mondays end 2022-11-28 (registered 12-05) and the holdout window 2026-09-28 so 28-day targets
  stay inside their partitions. Validation and holdout not run.

## H065 — Leverage share of trading: coins whose perp volume dwarfs their spot volume underperform (registered 2026-12-01, before computation)

* **Mechanism:** the ratio of perpetual-futures to spot trading volume measures how much of a coin's activity is leveraged
  speculation rather than ownership. High ratios mark crowded leveraged bets whose unwinds (liquidations, funding drain) push
  the price down over the following month. Competing view (Miller, F012/F013): an active perp makes shorting easy, which
  should *reduce* overpricing; within coins that all have perps, the leverage reading predicts a negative slope.
* **Design (E083):** monthly, top-200 universe (xs_panel), coins whose USDⓈ-M perp (spot→perp map) has traded ≥ 30 days before the
  month start. LR = log(30-day perp quote volume / 30-day spot quote volume), both ending at the month start (perp volume from
  um 1h klines, spot from the panel). Target: next-month log return in excess of the EW universe (E067 conventions).
  **Primary:** Fama–MacBeth slope of the target on the demeaned rank of LR (E048 `fm`), Newey–West t (3 lags), ≥ 20 coins.
  **Gates:** discovery 2020-07..2022-12 slope < 0 and t ≤ −2.0 → validation 2023–24 t ≤ −1.65 → holdout 2025-01..2026-10
  single run (new characteristic; its holdout is unspent).
* **Economics (A2):** quintile book long the lowest-LR fifth / short the highest, simple returns, 15 bp per side on turnover.
* **Secondary:** joint slope with IVOL and log age; rank correlation of LR with 30-day funding and with IVOL; by year.
* **H065 discovery (E083, 30 months 2020-07..2022-12, 97 coins/month): REJECTED at discovery.** FM slope −2.05%/month (NW t
  −1.12); by year 2020 −2.7, 2021 −2.5, 2022 −1.3% (sign stable, small). Joint with IVOL and age: LR −1.02% (t −0.37), IVOL
  −4.47% (t −2.04). LR correlates with IVOL (+0.21), youth (−0.23 with log age) and — unexpectedly — negatively with funding
  (−0.16). Median perp volume 3.4× spot. Simple-return quintile book +0.95%/month (t 0.25), worst −64%. Validation and holdout
  not run.
* **H062 addendum (2026-12-01, before downloading ETH quotes):** the same E080 measurement on `EOHSummary/ETHUSDT`
  (2023-05..10), to replace the BTC cost borrowed by P012 in reporting only (P012's scoring cost stays as registered).
* **H062 ETH addendum result (E080 ETHUSDT, 101 days):** half-spread 0.61 vol points (IQR 0.39–1.29), fee 0.27, hedging 0.80,
  **total 1.77** (IQR 1.45–2.44). Against ETH's validation premium (+6.0 points, H063) the net is ≈ +4.2 points (the
  `net_premium_vol_pts` field in `E080_results_ETHUSDT.json` uses BTC's gross premium and should be ignored for ETH).

## H066 — Round-number crossings trigger stop-loss cascades (Osler) (registered 2026-12-01, before computation)

* **Mechanism:** stop-loss orders cluster just beyond round prices and take-profit orders just before them (Osler 2000, 2005,
  FX). When the price crosses a round level, triggered stops add flow in the direction of the move, so moves that cross a round
  number continue more than equal-size moves that do not.
* **Design (E084):** BTCUSDT and ETHUSDT spot 1h bars; round levels = multiples of $1,000 (BTC) and $100 (ETH). Hour h is a
  CROSS if [min(c_{h−1}, c_h), max(c_{h−1}, c_h)] contains a round level (close-to-close). Signed next return z_h =
  sign(r_h) × r_{h+1} (log, bp). **Primary:** pooled OLS of z_h on a CROSS dummy plus fixed effects for asset × year × decile of
  |r_h| (equal-size moves as controls), Newey–West t (24 lags) on the dummy. **Gates:** discovery 2018-01..2022-12 coefficient
  > 0 and t ≥ 2.0 → validation 2023–24 t ≥ 1.65 → holdout 2025-01..2026-10 single run (round-number family is new).
* **Economics:** a perp taker trade in the move's direction for one hour after each crossing: mean signed next return minus
  10 bp round trip (5 bp per side), reported with t; must be > 0.
* **Secondary:** REJECT hours (the hour's high/low touched a round level but the close stayed on the starting side): z_h
  coefficient (Osler predicts reversal, < 0); 4-hour horizon; $10,000 (BTC) / $1,000 (ETH) "major" levels; by year.
* **H066 discovery (E084, 86,985 hours, 8,155 crossings): REJECTED at discovery — opposite sign.** CROSS coefficient
  **−5.64 bp (NW t −3.44)**: moves that cross a round level *reverse* more than equal-size moves that do not. BTC −5.4 (t −2.95),
  ETH −6.0 (t −2.29); 4-hour −8.1 bp (t −3.79); major levels −5.6 (t −1.49); every year negative (2018 −9.5, 2019 −2.4,
  2020 −14.5, 2021 −5.8, 2022 −2.1). REJECT hours (touched but not crossed) +4.1 bp (t 1.97) — continuation, also opposite to
  Osler. Continuation trade: −3.5 bp gross, −13.5 net per event. Crossing hours are large moves (|r| 138 bp vs 58 bp average).

## H066b — Round-number crossings reverse (registered 2026-12-01, POST-HOC from H066 discovery)

* **Disclosure:** sign chosen after H066's discovery result (−5.64 bp, t −3.44). Candidate mechanism: resting limit orders
  (take-profit sells above / bargain bids below) cluster at round levels; a crossing move consumes them and overshoots, and the
  liquidity just beyond the level is thinner, so the move retraces; equivalently, crossings attract late momentum traders.
* **Design:** identical to H066 (E084, same code, same fixed effects). **Validation 2023–24 single run: CROSS coefficient < 0
  with NW t ≤ −1.65**; falsified if ≥ 0. Pass → holdout single run with the same criterion (round-number family unspent).
* **Economics (reported, must be > 0 to call it viable):** fade each crossing for 4 hours on the perp: mean of −z4 minus 10 bp.
* **H066b validation (E084, 35,059 hours, 4,685 crossings): NOT REPLICATED** (t > −1.65). CROSS −1.67 bp (NW t −1.37);
  BTC −2.8 (t −2.06), ETH −0.1 (t −0.06); 4-hour −1.5 (t −1.0); 2023 −7.1 (t −3.34), 2024 +0.9 (t 0.62). REJECT hours +2.2
  (t 1.47). Fade-for-4-hours trade: +2.9 bp gross, −7.1 bp net (t −3.86). Like other hourly regularities, real in 2018–23 and
  gone in 2024; never larger than a taker round trip. Holdout not run.

## H067 — High leverage erodes the variance premium (registered 2026-12-01, before computation)

* **Mechanism:** when perp funding is high, longs are crowded and leveraged; forced unwinds produce realized-volatility bursts
  that implied volatility under-prices, so the forward variance premium (implied minus subsequently realized) is smaller —
  possibly negative — after high-funding periods. Practical use: a filter for when not to sell variance (P011/P012).
* **Design (E085):** BTC and ETH separately (E072 / E081 definitions of VRP_fwd(d), d in 2023-07-01..2024-11-30). Leverage
  F(d) = own USDⓈ-M perp funding summed over the 7 days to 00:00 UTC d, annualized (×365/7). OLS of VRP_fwd on F,
  Newey–West t (30 lags). **Validation pass:** both slopes < 0 and mean t ≤ −1.65; falsified if both ≥ 0. No discovery
  period (BVOL starts 2023-06); holdout spent for the BVOL family → a pass becomes a prospective conditioning rule (P013).
* **Secondary:** market leverage regime (E034 `regime()`, median funding of the original perps) instead of own funding;
  mean VRP_fwd by funding tercile; month-start rule "sell only when F is below its trailing 90-day median" vs always selling
  (mean, Sharpe, worst month).
* **H067 validation (E085, 514 days each): FALSIFIED** (both slopes ≥ 0). BTC slope on own 7-day funding +0.099 (NW t 0.60),
  ETH +0.010 (t 0.06); on market leverage +0.026 (t 0.15) / −0.041 (t −0.28). VRP_fwd by funding tercile, low / mid / high:
  BTC 0.090 / 0.042 / 0.120, ETH 0.067 / 0.016 / 0.099 — highest, not lowest, after high funding. The month-start rule
  "sell only when funding is below its 90-day median" lowers BTC's Sharpe from 1.92 to 0.55 and ETH's from 1.03 to −0.11
  with the same worst month. No conditioning rule is added; P011/P012 stay unconditional.

## H068 — Same-calendar-month return seasonality in the cross-section (Heston–Sadka) (registered 2026-12-01, before computation)

* **Mechanism:** recurring, calendar-tied flows (token-unlock anniversaries, annual staking/airdrop cycles, fiscal-year and
  tax-related selling, recurring ecosystem events) make a coin's relative return in a given calendar month repeat in later
  years (Heston & Sadka 2008, equities).
* **Design (E086):** top-200 universe (xs_panel, membership at the month start), monthly log returns in excess of the EW
  universe. S_i(m) = mean of coin i's excess return in the same calendar month 12, 24 and 36 months earlier (≥ 1 available).
  **Primary:** Fama–MacBeth slope of the month-m excess return on the demeaned rank of S (E048 `fm`), Newey–West t (3 lags),
  ≥ 20 coins. **Gates:** discovery 2019-07..2022-12 slope > 0 and t ≥ 2.0 → validation 2023–24 t ≥ 1.65 → holdout
  2025-01..2026-10 single run (seasonality family new).
* **Economics (A2):** quintile book long high-S / short low-S, simple returns, 15 bp per side on turnover.
* **Secondary:** non-seasonal control (mean excess return over lags 1–11 excluding the same month: should not predict);
  lag-12 only; by year.
* **H068 discovery (E086, 42 months, 86 coins/month, 1.6 seasonal lags on average): REJECTED at discovery.** FM slope
  −0.78%/month (NW t −0.47); lag-12 only −1.72% (t −1.07); non-seasonal control −3.31% (t −1.47); by year 2020 −3.5, 2021
  −0.2, 2022 +0.9 (2019 months have < 20 coins with a year of history). Simple-return book −3.7%/month (t −1.48). No
  calendar seasonality; crypto histories are short (≤ 3 lags). Validation and holdout not run.

## H069 — Crowded-short new listings squeeze: entry funding predicts the listing short's outcome (registered 2026-12-01, before computation)

* **Mechanism:** when a newly listed perp already has negative funding at the short's entry, shorts are crowded; the squeeze
  risk that F014 identified as the barrier to the listing short is then highest. Prediction: the P007 short's net outcome rises
  with entry funding (worse when funding is negative). Practical use: a skip rule for P007 (as a separate prospective variant).
* **Sample:** E044 events with a perp, discovery + validation pooled (2020–2024; n = 24 + 61 = 85; the listing family's
  holdout is spent). Entry funding f0 = sum of the perp's funding settlements in (a − 24h, a], a = d0 + 2 days (8h-equivalent
  rates averaged and annualized). Outcome: E044 `short_net` (simple returns, costs and actual funding included).
* **Primary:** OLS slope of short_net on f0 with HC3 t, and Spearman ρ; pass if both > 0 and OLS t ≥ 2.0. **Decision rule
  evaluated:** skip events with f0 < 0 — mean / median / worst short_net of kept vs skipped events.
* **Secondary:** run-up over d0..a (listing pump) and its interaction; discovery and validation separately.
* **H069 result (E087, 82 events with entry funding, 2020–24): NOT SUPPORTED** (OLS t < 2.0). Slope +0.037 (HC3 t 0.60),
  Spearman +0.14 (p 0.21); discovery t 0.77 (n 21), validation t 1.50 (n 61, ρ 0.27). Entry funding was negative for 46% of
  events (median +10.5%/yr). Skip rule f0 < 0: kept events mean +11.9% / median +27.4% / worst −396% / hit 82%; skipped
  events +9.1% / +27.4% / −156% / 74% — the worst squeeze had non-negative funding. No P007 variant is registered.

## H070 — Capacity of the unlock-window short (P006) from order-book depth (registered 2026-12-01, design study, before downloading depth data for these events)

* **Question:** as H059 for P006: how large can each unlock short be before market impact eats its small edge (validation
  shortable events: mean CAR[−5,+5] −2.2%, median −3.1%, log, market-adjusted)? Validation data only.
* **Events:** E038 validation events with a perp at the event (`shortable`, n 165): entry 00:00 UTC on d0−5 (sell the perp →
  bid depth), exit 00:00 UTC on d0+5 (buy → ask depth); first-hour median of the perp's `bookDepth` curve on each day.
* **Impact model:** identical to E077 (linear-interpolated cumulative depth, single sweep, Q > depth at 5% = infeasible).
* **Frozen definition:** practical per-event capacity = largest Q in {$10k, 25k, 50k, 100k, 250k, 500k, 1M} with ≥ 90% of
  events feasible and mean round-trip slippage ≤ 50 bp (about a quarter of the mean edge). Edge after slippage reported as
  −CAR[−5,+5] − 30 bp fees − slippage (log-return edge, descriptive). Sizing note for P006; scoring unchanged.
* **H070 result (E088, 160 of 165 validation events with depth):** median notional within 1% at entry **$698k** on the bid
  (10th percentile $182k), $667k on the ask at exit. Round-trip slippage mean / median: $50k 12 / 8 bp; **$100k 25 / 15 bp**;
  $250k 57 / 34 bp (96% feasible); $500k 78 / 52 bp (79%); $1M 110 / 89 bp (62%). **Practical capacity (frozen) = $100k per
  event.** Log-return edge after 30 bp fees and slippage: mean +2.16% / median +2.71% at $100k (before: +2.70% / +3.11%;
  descriptive — P006's simple-return history is +0.7–1.5% mean). Unlock coins are deeper than new listings; at the edge's
  smaller size the binding level is ≈ $100–250k per event.

## H071 — USDT premium over USDC signals offshore buying pressure (registered 2026-12-01, before downloading stablecoin-pair data)

* **Mechanism:** offshore traders fund crypto purchases with USDT; when their demand for USDT rises, USDT trades at a premium
  to USDC on Binance (USDCUSDT below 1), and the buying that follows lifts BTC over the next days (analogous to OTC USDT premia
  as a capital-inflow gauge).
* **Data (new):** Binance spot USDCUSDT 1h klines (from 2018-12), stored with provenance. Prices below 1 = USDT premium.
* **Design (E089):** P(d) = mean of hourly closes of USDCUSDT over UTC day d−1 (strictly before 00:00 UTC d). Premium
  m(d) = −log P(d). z(d) = (m(d) − mean)/std of m over the previous 30 days (≥ 20), clipped at ±4. Target: BTCUSDT log return
  00:00 UTC d → d+7. **Primary:** daily OLS of the target on z, Newey–West t (7 lags). **Gates:** discovery 2019-01..2022-12
  slope > 0 and t ≥ 2.0 → validation 2023–24 t ≥ 1.65 → holdout 2025-01..2026-10 single run (family new).
* **Secondary:** raw m instead of z; 1-day target; the top-50 EW basket; excluding 2023-03-10..2023-03-20 (USDC depeg); by year.
* **H071 discovery (E089, 1,362 days 2019–22; USDT premium mean −1.1 bp, s.d. 30 bp): REJECTED at discovery.** Slope +37.6 bp
  of 7-day BTC return per 1-s.d. of z (NW t 0.97); 1-day t 0.98; top-50 basket t 1.11; raw premium level t −2.05 (opposite
  sign); by year 2019 +0.82, 2020 −0.83, 2021 +1.03, 2022 +1.39 (t). Data: Binance USDCUSDT archive has no files for 5 months
  (USDC pairs were suspended in 2022-09..2023-01). Validation not run.

## H072 — Session drift: BTC earns its return outside US trading hours (registered 2026-12-01, before computation)

* **Mechanism:** as the equity "overnight" anomaly (Lou, Polk & Skouras 2019): institutions and US arbitrageurs trade during US
  hours and lean against retail-driven moves made in other sessions, so returns accrue outside US hours and US hours carry
  negative drift relative to them.
* **Design (E090):** BTCUSDT spot 1h log returns; US session = bars opening 14:00–20:00 UTC (7 hours) on weekdays; OTHER = all
  other hours (weekends entirely OTHER). Daily D(d) = mean hourly return in OTHER − mean hourly return in US (weekdays only).
  **Primary:** mean D > 0, Newey–West t (5 lags). **Gates:** discovery 2018-01..2022-12 t ≥ 2.0 → validation 2023–24 t ≥ 1.65 →
  holdout single run. Secondary: ETH; post-ETF (2024-01-11 onward) split within validation; by year.
* **Economics:** long BTC only outside US hours on weekdays (flat 14:00–21:00 UTC), 5 bp per side, two trades per weekday,
  vs buy-and-hold: annual return and Sharpe.
* **H072 discovery (E090, 1,303 weekdays 2018–22): REJECTED at discovery.** OTHER minus US hours +0.72 bp/hour (NW t 0.64);
  US hours −0.52, other weekday hours +0.22, weekends +0.11 bp/hour; by year t +0.28, −0.32, −1.11, +1.82, +0.26. ETH +0.99
  (t 0.74). Strategy flat during US hours: BTC +8.0%/yr (Sharpe 0.12) vs buy-and-hold +31.4% (0.42). Validation not run.

## H073 — CME weekend gap reverses during the following CME week (registered 2026-12-02, before computation)

* **Mechanism (folk claim, "CME gaps get filled"):** CME bitcoin futures stop trading over the weekend; spot moves made while
  the regulated, institutional venue is closed are made by thinner, retail-heavy books and should partly reverse once CME
  reopens. The competing null: "gap fills" are what a random walk does near its recent level.
* **Design (E091):** BTCUSDT spot 1h closes. Friday close F = price at Friday 22:00 UTC; Sunday reopen S = price at Sunday
  23:00 UTC (fixed UTC times cover both DST regimes of the 16:00/17:00 CT session). Weekend move W = log(S/F). Target Y =
  log(F_next/S), F_next = following Friday 22:00 UTC. **Primary:** weekly OLS of Y on W, HAC t (2 lags); predicted slope < 0.
  **Gates:** discovery 2018-01..2022-12 slope < 0 and t ≤ −2.0 → validation 2023–24 t ≤ −1.65 → holdout single run (new family).
* **Secondary:** (a) fill rate: share of weeks in which BTC trades back through F (hourly low ≤ F ≤ hourly high) before F_next,
  vs a placebo of equal-length weekday windows (Tuesday 22:00 → Thursday 23:00, fill within the next 5 days); two-proportion z;
  (b) |W| > 1% subsample; (c) ETH; (d) by year.
* **Economics:** fade weekends with |W| > 1%: enter at S against W, exit at the first hourly close beyond F (fill) or at F_next;
  5 bp per side; mean, median, worst trade, hit rate.

## H074 — Nearness to the 52-week high predicts higher returns (registered 2026-12-02, before computation)

* **Mechanism (George & Hwang 2004):** traders anchor on the 52-week high and under-react to good news that pushes a price near
  it; coins near their high drift up, coins far below drift down. In crypto the long-run reversal (H018, falsified in holdout)
  and the lottery effects could produce the opposite sign, so the test is two-sided in spirit but the gate is the paper's sign.
* **Design (E092):** daily panel (`xs_panel.build`, all symbols, top-200 by 30-day volume). At each month start d: PH = P(d) /
  max of daily closes over (d−365, d]; requires ≥ 300 non-missing closes in that window. Target: next-month abnormal log return
  (minus EW universe mean), as in E083. **Primary:** monthly Fama–MacBeth slope on the demeaned rank of PH, NW t (3 lags);
  predicted > 0. **Gates:** discovery 2019-01..2022-12 t ≥ 2.0 → validation 2023–24 t ≥ 1.65 → holdout single run.
* **Secondary:** joint with past 12-month return (skip the last month), IVOL and log age; by year.
* **Economics (A2 simple returns):** top-minus-bottom quintile of PH, monthly rebalance, 15 bp per unit turnover: mean, t, Sharpe,
  median, worst month.

## H075 — Downside beta to BTC earns a premium (registered 2026-12-02, before computation)

* **Mechanism (Ang, Chen & Xing 2006):** investors dislike assets that fall hardest when the market falls, so coins with high
  beta on BTC down-days must offer higher expected returns, beyond ordinary beta (betting-against-beta, H028, was not supported).
* **Design (E093):** same panel and month grid as E092. Over the trailing 180 days (≥ 120 joint observations), β = OLS beta of
  daily log returns on BTC; β− = beta using only days with BTC return below its 180-day mean (≥ 40 such days). Signal: relative
  downside beta Δβ = β− − β. Target: next-month abnormal log return. **Primary:** FM slope on the demeaned rank of Δβ, NW t (3);
  predicted > 0. **Gates:** discovery 2019-01..2022-12 t ≥ 2.0 → validation 2023–24 t ≥ 1.65 → holdout single run.
* **Secondary:** β− alone; joint with β, IVOL, log age; upside beta β+ (Δβ+ = β+ − β, predicted ≤ 0); by year.
* **Economics (A2):** top-minus-bottom quintile of Δβ, monthly, 15 bp per unit turnover.

## H073–H075 discovery results (2026-12-02)

* **H073 discovery (E091, 258 weeks 2018–22): REJECTED at discovery.** Slope of the CME-week return on the weekend move +0.13
  (HAC t 0.61; continuation, not reversal); |W| > 1% subsample +0.12 (t 0.58); ETH +0.22 (t 1.30); by year t −0.50, −0.14,
  +0.71, +1.14, +0.65. Fill rate 74% vs 60% for weekday placebo windows (z 3.56), **but** a post-hoc diagnostic (not registered)
  shows both are at or below the random-walk fill probability given the move size and trailing hourly volatility (weekend
  excess −2.8 pp, t −1.19; placebo −6.0 pp): weekend gaps fill more often only because weekend moves are smaller. Fade trade
  (|W| > 1%, 165 trades): hit 68%, median +2.0%, mean −0.75% (t −1.27), worst −32.7% — the classic high-hit, negative-mean
  profile. Validation not run.
* **H074 discovery (E092; 36 months 2020–22 with ≥ 20 coins — 2019 months have < 20 coins with a full year of prices and drop
  out of the Fama–MacBeth by the standing rule): REJECTED at discovery.** PH slope +1.26%/mo (NW t 0.59); by year +2.5, +3.4,
  −2.1%. Rank correlation with past 12-month return 0.56. Joint with past 12-month return, IVOL and log age: PH +5.35%/mo
  (t 2.03), past return −5.4% (t −1.70), IVOL −5.4% (t −3.76). Top-minus-bottom PH book (simple) +6.0%/mo (t 1.45), Sharpe
  0.73, median +2.1%, worst −63%. Validation of the primary not run.
* **H075 discovery (E093; 43 months 2019-06..2022-12): REJECTED at discovery.** Relative downside beta slope −1.05%/mo (NW t
  −0.40); β− alone −2.22% (t −0.93); β alone −0.38% (t −0.24); upside relative beta −0.48% (t −0.21). Joint with β, IVOL, age:
  Δβ −0.01% (t 0.00). Median β 1.12 vs β− 1.42 (alts fall harder with BTC than they rise). Quintile book −1.25%/mo (t −0.36).

## H074b — Nearness to the 52-week high, conditional on past return, IVOL and age (registered 2026-12-02, post-hoc from H074 discovery secondary; validation untouched)

* **Motivation:** George & Hwang's claim is that the 52-week-high effect dominates momentum; in crypto PH is strongly tied to
  past 12-month returns (ρ 0.56), which reverse (H018 in discovery/validation). The H074 discovery secondary gave PH +5.35%/mo
  (t 2.03) holding past return, IVOL and age fixed. This is a post-hoc specification: it gets one validation test only.
* **Test (E092 `run_b`):** validation 2023–24 monthly Fama–MacBeth on demeaned ranks of [PH, past 12-month return (skip 1 month),
  IVOL, log age], same rows as E092. **Pass:** PH slope > 0 and NW t (3) ≥ 1.65. If it passes, the holdout is a single run.
* **Economics (reported either way, A2):** each month, the residual of rank(PH) after cross-sectional OLS on the ranks of the
  three controls; top-minus-bottom quintile of that residual, simple returns, 15 bp per unit turnover.
* **H074b validation (E092 `run_b`, 24 months 2023–24): NOT REPLICATED.** PH slope +0.33%/mo (NW t 0.13) in the joint model
  (2023 −0.01%, 2024 +0.66%); past return +0.07% (t 0.03), IVOL −6.22% (t −3.17), log age +2.12% (t 0.99); PH alone −0.98%
  (t −0.40). Residual-PH quintile book (simple) +1.44%/mo (t 0.60), Sharpe 0.47, worst −27.6%. Holdout not run.

## H076 — Weekly reversal among liquid coins (registered 2026-12-02, before computation)

* **Mechanism (Lehmann 1990; Lo & MacKinlay 1990):** liquidity providers absorb one-week order-flow imbalances and are paid by
  a partial reversal the following week. Distinct from H001 (hourly time series), H009 (long-tail winners, 7 days) and H007/H018
  (monthly and 3–12-month horizons).
* **Design (E094):** daily panel `xs_panel.build(top_n=100, symbols="all")`. Weekly grid: Mondays 00:00 UTC. Signal: past-week
  abnormal log return (coin minus EW universe mean) over (d−7, d]. Target: next-week abnormal log return over (d, d+7]; coins in
  the universe at d with ≥ 6 of 7 target returns. **Primary:** weekly Fama–MacBeth slope on the demeaned rank of the signal,
  NW t (4 lags); predicted < 0. **Gates:** discovery 2019-01..2022-12 t ≤ −2.0 → validation 2023–24 t ≤ −1.65 → holdout single
  run (cross-sectional family; this hypothesis unspent).
* **Secondary:** 1-day skip (target (d+1, d+8]); top-50 only; by year.
* **Economics (A2):** long bottom quintile, short top quintile of past-week return, weekly, simple returns, 15 bp per unit of
  turnover: mean, t, Sharpe, median, worst week.

## H077 — Volume decides whether a weekly move reverses or continues (registered 2026-12-02, before computation)

* **Mechanism (Campbell, Grossman & Wang 1993; Llorente, Michaely, Saar & Wang 2002):** moves on unusual volume without news are
  liquidity-driven and reverse; moves on unusual volume with private information continue. In equities, high-volume moves
  reverse less. **Prediction:** the reversal is weaker (interaction > 0) for coins whose past-week volume is high relative to
  their own history.
* **Design (E094, same rows as H076):** abnormal turnover v = log(quote volume over (d−7, d]) − log(mean weekly quote volume over
  the previous 8 weeks (d−63, d−7]). Weekly cross-sectional OLS of the next-week abnormal return on demeaned ranks of past
  return R, v, and the product of the two demeaned ranks. **Primary:** interaction coefficient > 0, NW t (4) ≥ 2.0 in discovery
  2019–22 → validation t ≥ 1.65 → holdout single run.
* **Economics:** the H076 reversal book restricted to coins with below-median v (low-volume moves) vs above-median v.

## H078 — Hourly pump events in small coins reverse over the next three days (registered 2026-12-02, before computation)

* **Mechanism (pump-and-dump literature: Kamps & Kleinberg 2018; Li, Shin & Wang 2021):** coordinated or attention pumps in thin
  coins lift the price within an hour on a volume burst; once the buying stops, the price falls back. Mechanical short barriers
  (M1') predict the reversal is larger where no perp exists.
* **Design (E095):** all spot USDT symbols (588 universe, excluding BTC/ETH and stables), hourly. Event hour h: log return
  > 0.15 and quote volume > 10 × the median hourly quote volume of the previous 168 hours (≥ 100 hours present); symbol has
  ≥ 30 days of history; at most one event per symbol per 72 hours (first one kept). Entry at the close of h+1 (one bar after
  the event bar closes). CAR = sum of (coin − BTC) hourly log returns over bars h+2..h+73 (72 hours). **Primary:** mean CAR < 0;
  t from daily means of event CARs (events grouped by event day), NW (3 lags). **Gates:** discovery 2018-01..2022-12 t ≤ −2.0 →
  validation 2023–24 t ≤ −1.65 → holdout single run (new family).
* **Secondary:** CAR over h+2..h+25; the event-hour return itself and the h+1 bar; subsets with and without a USD-M perp listed
  before h; median, share negative.
* **Economics (perp subset, A2):** short the perp-listed coins from the close of h+1 to h+73, BTC-hedged, simple returns, 20 bp per
  side plus 10 bp hedge costs (funding not modelled; noted): mean, median, worst, hit, t.

## H076–H078 discovery results (2026-12-02)

* **H076 discovery (E094, 207 weeks 2019–22, 82 coins/week): REJECTED at discovery.** Weekly FM slope on past-week return rank
  −9.2 bp (NW t −0.16); by year −19, +96, −19, −98 bp; 1-day skip −22 bp (t −0.41); top-50 +29 bp (t 0.48). Reversal quintile
  book (simple, 15 bp/turnover) −1.40%/week (t −2.25), Sharpe −1.08, worst −48.6%: shorting last week's winners loses in simple
  returns. Validation not run.
* **H077 discovery (E094): REJECTED at discovery (wrong sign).** Interaction of past return × abnormal volume −249 bp (NW t
  −1.49), negative in every year: high-volume moves reverse *more*, not less (opposite of Llorente et al.). Abnormal volume alone
  −102 bp (t −1.52). Reversal book on low-volume moves +0.36%/wk (t 0.42); on high-volume moves −1.76%/wk (t −2.26).
* **H078 discovery (E095, 1,871 events in 303 coins, 2018–22; event hour median +21.4% on 68× median volume): PASSES discovery
  gate.** CAR (coin − BTC, log) over h+2..h+73: mean −8.02%, median −9.73%, 74.6% negative, daily-mean NW t −5.16. The h+1 bar
  alone −3.68% (t −14.2); h+2..h+25 −3.63% (t −7.65). Without a perp: −8.08% (t −12.78, 1,528 events); with a perp: −7.76%
  (t −1.70, 343 events). By year all negative (t −5.2, −3.9, −3.1, −6.2, −3.4). **Economics:** BTC-hedged perp-subset short
  (simple, 50 bp round trip, spot prices as proxy, funding not modelled) +0.45%/trade (t 0.34), median +4.85%, hit 65.5%,
  worst −126%. Descriptive (added before validation, A2; not a gate): simple abnormal 72h return −4.72% (t −8.63) all events,
  −5.57% without a perp, ≈ −1% with a perp — the money-relevant reversal sits where shorting is impossible (M1').
  → Validation 2023–24 (t ≤ −1.65) to be run once, after this commit.

## H078 validation (E095, 2026-12-02): PASS

* 1,000 events in 306 coins (2023–24; event hour median +20.5% on 107× median volume). CAR h+2..h+73 mean −8.23%, median
  −10.93%, 77.4% negative, daily-mean NW t **−9.90** (gate t ≤ −1.65: PASS). 2023 −8.15% (t −6.91), 2024 −8.32% (t −7.18).
  Without a perp −8.31% (t −7.52); with a perp −8.11% (t −7.24). h+1 bar −2.85% (t −8.07). Simple abnormal (descriptive)
  −5.79% (t −5.59). Spot-proxy perp short (BTC-hedged, 50 bp round trip, no funding): +5.39%/trade (t 4.79), median +9.27%,
  hit 72.8%, worst −118.6%, n 364. The holdout is a single run, together with H078-S below.

## H078-S — BTC-hedged perp short after pump events (registered 2026-12-02, after H078 validation, before any holdout read)

* **Design (E096):** H078 events (from E095's event file for the partition) whose coin had a USD-M perp listed before the event
  hour. Short the perp (spot→perp map; 1000x contracts use their own price, returns are unaffected) at the **perp** close of
  bar h+1 and cover at the perp close of bar h+73; long BTCUSDT spot over the same 72 hours as the hedge. Per-trade simple P&L =
  −(perp exit/entry − 1) + BTC simple return + Σ funding rates settled in (entry, exit] (shorts receive positive funding) −
  50 bp (20 bp per side on the perp, 10 bp for the hedge). Events without perp prices at both times are dropped and counted.
* **Statistics:** per-trade mean, median, hit, worst, share of total P&L from the top 5 trades; t of the per-trade mean
  (iid) and t of monthly mean P&L (NW 2 lags) — **the monthly t is the gate**.
* **Gates:** validation 2023–24 (design check, perp prices and funding): mean > 0 and monthly t ≥ 2.0. Holdout 2025-01..2026-10
  (single run, same code, events from E095 holdout run): mean > 0 and monthly t ≥ 1.65 → ECONOMICALLY VIABLE candidate →
  prospective registration. Tail risk is reported, not gated: worst trade, and P&L with each trade's loss capped at −100%
  (a short can lose more than its notional; a cap shows how much rests on the worst names).
* **H078-S validation (E096, 338 trades in 174 coins 2023–24; 26 events dropped for missing perp bars): FAILS the design gate.**
  Mean +2.38%/trade (iid t 2.01), median +5.41%, hit 65.4%; monthly mean +2.04%, **monthly NW t 1.89 < 2.0**; 62.5% of months
  positive; worst −145.8%; 10 trades lost > 50%; top-5 trades 29% of P&L; capped at −100% +2.58%. Funding *cost* the short
  −1.05%/trade (funding turns negative after pumps), and the perp fell −2.86% over the window vs a much larger spot decline
  (perps re-price faster, so less is left at entry). 2023 +4.66%, 2024 +0.80%. **No holdout run for H078-S.** The H078
  statistical holdout (registered single run) proceeds.

## H078 holdout (E095, single run, 2026-12-02; access logged): **REPLICATED**

* 1,263 events in 374 coins (2025-01..2026-10; event hour median +21.5% on 111× median volume). CAR h+2..h+73 mean **−11.39%**,
  median −13.14%, 79.3% negative, daily-mean NW t **−10.93** (gate t ≤ −1.65: PASS). 2025 −10.14% (t −8.01), 2026 −12.51%
  (t −7.51). h+1 bar −2.53% (t −7.07); h+2..h+25 −7.59% (t −10.35). Most events now have a perp (1,009 with, 254 without; both
  ≈ −11 to −12%). Simple abnormal (descriptive) −7.20% (t −4.20). The registered spot-proxy perp short shows +6.38%/trade
  (t 5.47), worst −643%; in validation the same proxy overstated the real perp short by ~3 points (funding and perp pricing,
  H078-S), so it is not an economic verdict. H078-S (perp prices + funding) failed its validation gate and was not run on the
  holdout. Economics go to prospective P013.

## H079 — Hourly crash events in small coins rebound over the next three days (registered 2026-12-02, before computation)

* **Mechanism:** the mirror of H078. A one-hour collapse on a volume burst in a thin coin is often forced selling (stop cascades,
  liquidations on other venues, a single holder exiting); liquidity providers who absorb it are paid by a partial rebound.
  H005 (liquidation overshoot in BTC/ETH and 22 perps) was rejected, so the prior is weak; small coins are the untested part.
* **Design (E097, E095 code with the sign flipped):** event hour h: log return < −0.15 and quote volume > 10 × the median hourly
  volume of the previous 168 hours; ≥ 30 days of history; BTC/ETH and stables excluded; one event per symbol per 72 hours.
  Events with log return < −1.0 (a fall of more than 63% in one hour) are excluded as likely redenominations or data events and
  counted. CAR = Σ (coin − BTC) hourly log returns over bars h+2..h+73. **Primary:** mean CAR > 0, t from daily means of event
  CARs (NW 3 lags). **Gates:** discovery 2018–22 t ≥ 2.0 → validation 2023–24 t ≥ 1.65 → holdout single run (new family).
* **Secondary:** h+1 bar; h+2..h+25; events with and without a perp; events where BTC itself fell > 3% in hour h (market-wide)
  vs not; simple-return abnormal 72h return (A2, descriptive).

## H080 — Perp prices lead spot prices in altcoins, beyond bid-ask bounce (registered 2026-12-02, before computation)

* **Mechanism:** price discovery happens on the leveraged perp market (H078-S found the perp re-prices faster after pumps);
  spot follows with a lag. If so, an unusually high perp-over-spot basis predicts a spot rise.
* **Design (E098):** coins with a USD-M perp (spot→perp map), BTC/ETH excluded; hourly closes of both. Basis b = log(perp close /
  spot close) at the end of hour h; deviation dev = b − mean of b over the previous 24 hours (≥ 20 present). Target: spot log
  return of bar h+2 (one bar skipped, so the bid-ask bounce of the closes that define dev cannot drive the result).
  **Primary:** hourly cross-sectional slope of the target on the demeaned rank of dev (hours with ≥ 20 coins), NW t (24 lags);
  predicted > 0. **Gates:** discovery 2020-01..2022-12 t ≥ 2.0 → validation 2023–24 t ≥ 1.65 → holdout single run.
* **Secondary:** unskipped target (bar h+1); perp target at h+2 (does the perp also move, or only spot?); by year.
* **Economics:** top-minus-bottom decile of dev, spot bar h+2 return spread in bp per hour, against a 20 bp round-trip cost.

## H081 — Pumped coins keep underperforming for a month after the first three days (registered 2026-12-02, before computation)

* **Mechanism:** a pump marks a coin as a lottery ticket that attracted late buyers; the H048 IVOL/MAX lottery effect predicts
  slow underperformance beyond the immediate H078 giveback.
* **Design (E099):** H078 events from E095's event files; primary sample = events with no earlier event of the same coin in the
  previous 30 days. CAR30 = Σ (coin − BTC) hourly log returns over bars h+74..h+721 (days 4 to 30 after the pump). Events whose
  window crosses the partition end are dropped. **Primary:** mean CAR30 < 0; t from daily means of event CARs grouped by event day,
  NW (30 lags, windows overlap). **Gates:** discovery 2018–22 t ≤ −2.0 → validation 2023–24 t ≤ −1.65 → holdout single run.
* **Secondary:** all events; with/without perp; simple-return abnormal return (A2, descriptive); by year.

## H079–H081 discovery results (2026-12-02)

* **H079 discovery (E097, 435 events in 214 coins 2018–22; event hour median −16.8% on 73× volume; none below −63%): REJECTED
  (wrong sign).** CAR h+2..h+73 mean −10.07%, median −6.50%, 67.4% negative, t −2.42: crashes *continue*. h+1 bar −0.68% (t −1.32);
  h+2..h+25 −3.55% (t −2.66). No perp −7.28% (t −5.40); with perp −18.53% (median −4.63%, t −1.57). BTC also fell > 3% in the
  hour: −14.8% (t −1.15, 24 days); idiosyncratic crashes −8.63% (t −5.87). Simple abnormal (descriptive) −4.53% (t −3.72). By year
  all negative.
* **H080 discovery (E098, 157 perp-listed coins, 25,070 hours 2020–22, median 112 coins/hour; basis deviation s.d. 72.5 bp):
  REJECTED.** Skip-one-bar spot slope −0.35 bp (NW t −1.10); by year −2.48 (t −3.53), +0.24, +0.90 (t 2.55). Unskipped next-bar
  spot +9.76 bp (t 25.8) and decile spread +12.0 bp/hour (below a 20 bp round trip): spot closes the gap within the hour (part of
  it bid-ask bounce). Perp at h+2 −2.05 bp (t −6.54). Decile spread at h+2 −0.12 bp (t −0.27).
* **H081 discovery (E099, 1,194 first-in-30-day pump events 2018–22): REJECTED.** CAR days 4–30 mean −0.27%, median −3.93%, 55.9%
  negative, NW(30) t −0.25; all events −0.28% (t −0.64); with perp +5.37% (t 1.65); without −1.73% (t −0.56); simple abnormal
  +8.8% (right tail). The pump giveback is a three-day effect.

## H079b — Hourly crash events in small coins continue over the next three days (registered 2026-12-02, post-hoc from H079 discovery; validation untouched)

* **Motivation:** H079's discovery sign was the opposite of its prediction (−10.07%, t −2.42; idiosyncratic −8.63%, t −5.87).
  A plausible mechanism: one-hour crashes on volume are often news (exchange delisting notices, hacks, unlock dumps) that is
  priced in steps. Post-hoc, so one validation test, then a single holdout run if it passes.
* **Test:** E097 unchanged, validation 2023–24. **Pass:** primary mean CAR h+2..h+73 < 0 with daily-mean NW t ≤ −1.65.
* **H079b validation (E097, 305 events in 185 coins 2023–24): PASS.** CAR h+2..h+73 −9.15%, median −7.49%, 72.5% negative,
  daily-mean NW t **−9.14** (gate ≤ −1.65). 2023 −9.30% (t −6.90), 2024 −8.98% (t −6.07). No perp −11.92% (t −5.84); with perp
  −6.76% (t −8.68). Idiosyncratic −10.04% (t −9.41); BTC-down hours +4.35% (19 events). h+1 −1.08% (t −3.30). Simple abnormal
  (descriptive) −6.89% (t −8.23). Holdout single run follows, together with H079b-S.

## H079b-S — BTC-hedged perp short after crash events (registered 2026-12-02, after H079b validation, before any holdout read)

* Identical rules to H078-S (E096) applied to E097 events with a perp listed before the event hour: short the perp at the perp
  close of bar h+1, cover at bar h+73, long BTC spot hedge, funding received/paid, 50 bp round trip. Gate (validation design
  check): mean > 0 and monthly NW t (2) ≥ 2.0; holdout single run: mean > 0 and monthly t ≥ 1.65 → prospective registration.
  Tail statistics reported, not gated.
* **H079b-S validation (E096 on E097 events, 158 trades in 108 coins 2023–24; 6 dropped for missing perp bars): PASSES the design
  gate.** Mean +3.55%/trade (iid t 3.16), median +2.91%, hit 63.9%; 22 months with trades, monthly mean +6.84%, **monthly NW t
  4.45** (gate ≥ 2.0); 81.8% of months positive; worst −80.2%; 1 trade lost > 50%; top-5 trades 33% of P&L. Funding cost
  −0.55%/trade; perp return −4.47%. 2023 +3.23%, 2024 +3.91%. (E096 was generalised to take the event source; the H078-S
  validation result reproduces exactly: +2.38%, monthly t 1.89.) Holdout single runs of H079b and H079b-S follow.

## H079b / H079b-S holdout (single runs, 2026-12-02; access logged): **NOT REPLICATED / FAILED**

* **H079b (E097 holdout, 829 events in 399 coins 2025-01..2026-10):** event-mean CAR h+2..h+73 **+2.62%** (median +6.53%, 41.4%
  negative) while the daily-mean NW t is −4.29 (mean of daily means −6.75%). The registered pass needs mean < 0 **and** t ≤ −1.65:
  **the mean condition fails → NOT REPLICATED.** Post-run diagnostic on the saved event file (no further holdout read): 290 events
  fell on 2025-10-10 (market-wide liquidation cascade) and rebounded +19.3% on average; days with ≥ 20 events hold 320 events;
  the other 509 events average −7.51%. 2025 +8.27% event mean, 2026 −8.04% (t −3.61). With perp +3.70%, without −3.30%.
* **H079b-S (E096 on holdout crash events, 697 trades in 343 coins): FAILED.** Mean **−11.19%/trade** (t −7.06), median −9.57%,
  hit 37.6%, worst −673.9%, 28 trades lost > 50%; monthly mean −3.92% (NW t −1.80); funding −1.65%/trade; perp return +9.89%.
  2025 −15.61%, 2026 −2.78% (median +3.68%). Shorting after crashes is ruinous on market-wide crash days.
* Lesson (methodological): event studies on thin coins must pre-specify how market-wide clusters are handled; an event-weighted
  and a day-weighted statistic can disagree in sign when one day contributes a third of all events.

## H082 — Stealth volume: a volume burst with no price move precedes a rise (registered 2026-12-02, before computation)

* **Mechanism:** an hour of very high volume with an unchanged price means someone large traded against resting liquidity
  without moving it — accumulation ahead of news (an exchange listing elsewhere, a partnership) or a block that the market reads
  as informed. Prediction: positive abnormal return over the next three days.
* **Design (E100, E095 conventions):** event hour h: quote volume > 10 × median hourly volume of the previous 168 hours (≥ 100
  present), |log return of h| < 0.02, and |log return over the 24 hours before h| < 0.05; ≥ 30 days of history; BTC/ETH and
  stables excluded; one event per symbol per 72 hours. CAR = Σ (coin − BTC) hourly log returns over h+2..h+73. **Primary:**
  event-mean CAR > 0 **and** daily-mean NW t (3) ≥ 2.0 in discovery 2018–22 → validation 2023–24 (mean > 0, t ≥ 1.65) → holdout
  single run. **Cluster rule (F044 lesson):** hours in which ≥ 5 symbols meet the event condition are excluded and counted.
* **Secondary:** h+2..h+25; with/without perp; simple abnormal return (A2, descriptive); by year.

## H083 — Mechanism test: the pump reversal needs the volume burst (registered 2026-12-02, before computation)

* **Question:** is H078's reversal an attention/coordinated-buying effect (needs the burst) or a mechanical thin-book bounce
  (any big jump reverses)? Price jumps on ordinary volume test this.
* **Design (E100):** "quiet jumps": event hour h with log return > 0.15 and quote volume < 3 × the 168-hour median; otherwise as
  H078 (≥ 30 days, 72-hour spacing, BTC/ETH/stables excluded, cluster rule as H082). CAR h+2..h+73 vs BTC.
  **Primary:** quiet-jump event-mean CAR minus H078 event-mean CAR (same partition, E095 events) > 0, Welch t on event CARs
  ≥ 2.0 in discovery 2018–22 → validation 2023–24 t ≥ 1.65. No holdout (the H078 holdout is spent; this is a mechanism question).
* **Secondary:** quiet-jump CAR alone (mean, t); h+1 bar; with/without perp.

## H082–H083 discovery results (2026-12-02)

* **H082 discovery (E100 stealth, 8,262 events in 341 coins 2018–22; 2,487 cluster-hour events excluded; median volume 13.8×):
  REJECTED (wrong sign).** CAR h+2..h+73 −0.94%, median −1.27%, 59.6% negative, daily-mean t −2.99; h+2..h+25 −0.36% (t −2.48);
  with perp −1.38% (t −4.17), without −0.85% (t −1.80); by year t +0.69, −2.73, −1.50, −0.06, −3.38. Simple abnormal (descriptive)
  −0.47% (t −0.59): no money either way. 7 events had a zero 168-hour median volume (included per rule; excluding them leaves the
  mean at −0.94%). Validation not run.
* **H083 discovery (E100 quiet jumps): NOT SUPPORTED (underpowered).** Only 30 hourly jumps > 15% on < 3× normal volume in
  2018–22 (34 more in cluster hours excluded): CAR −3.74% (median −0.97%, t −0.81) vs H078 pumps −8.02%; difference +4.28 points,
  Welch t 1.15 (gate 2.0). The h+1 bar falls −2.84% (t −4.61), like pumps. Big jumps almost never happen without a volume burst, so
  the mechanism question cannot be settled with this design. Validation not run.

## H084–H086 — Protocol fundamentals from DefiLlama (registered 2026-12-02, while downloading; no fundamentals data inspected)

* **New data:** DefiLlama daily TVL (protocols and chains) and daily fees (protocols), matched to Binance spot symbols by token
  symbol (`scripts/fetch_defillama_fundamentals.py`; mapping in `data/manifests/defillama_symbol_map_2026-12-02.json`). Caveat:
  DefiLlama histories are the current vintage (backfills and methodology revisions), so they are not strictly point-in-time.
  CoinGecko market-cap history is unreachable from the shell, so cross-sectional valuation ratios cannot be built.
* **Common design (E101):** monthly, as E092: at month start d, coins in `xs_panel.build(top_n=200, symbols="all")` with matched
  fundamentals; target = next-month abnormal log return (vs the EW top-200 mean); controls = past 30-day log return, IVOL (30d),
  log age. Fundamentals at d use data dated ≤ d − 2 days (publication lag). Monthly FM on demeaned ranks, NW t (3 lags); months
  with ≥ 15 coins (smaller universe than the price panel; pre-registered threshold). **Gates for each:** discovery
  2021-01..2022-12 t ≥ 2.0 → validation 2023–24 t ≥ 1.65 → holdout single run. Economics (A2): top-minus-bottom tercile, simple
  returns, 15 bp per unit turnover.
* **H084 — TVL growth predicts returns (fundamental momentum):** signal = log(TVL_{d−2} / TVL_{d−32}), protocols and chains;
  TVL ≥ $1m at d−2. Predicted slope > 0. Mechanism: usage growth is under-reacted to by price. Secondary: joint with past
  return (TVL in USD partly moves with token prices).
* **H085 — Fee growth predicts returns:** signal = log(Σ fees over (d−32, d−2] / Σ fees over (d−62, d−32]), protocols with both sums
  > $10k. Predicted > 0.
* **H086 — Cheap versus own history:** signal = log(Σ fees over (d−32, d−2] / price_{d}) minus its mean over the previous 365 days
  of the same daily-rolled quantity (≥ 300 days). High = fees high relative to price vs the token's own past ("value"). Predicted
  > 0. Token supply changes bias this measure (dilution makes a token look cheap); noted, not corrected.

## H084–H086 discovery results (2026-12-02; E101; 303 tokens matched: 243 protocols, 60 chains)

* **H084 discovery (20 months 2021–22 with ≥ 15 coins, median 40 coins): REJECTED.** TVL-growth slope +1.45%/mo (NW t 0.34);
  2021 +10.1%, 2022 −4.3%. Joint with past return, IVOL, age: TVL growth +4.83% (t 1.16), IVOL −12.3% (t −2.22). Tercile book
  (simple) −0.13%/mo (t −0.06). Rank correlation with past 30-day return 0.31. Validation not run.
* **H085, H086 discovery: NOT TESTABLE.** DefiLlama fee histories cover too few Binance tokens in 2021–22 (median 10 and 8.5 coins
  per month; 2 and 0 months reach the registered 15). No statistic was computed. (E101 now reports insufficient coverage, < 6
  eligible months, instead of failing.)

## H085v, H086v — Fee growth and fees-to-price vs own history, validation-only (registered 2026-12-02, before any validation read)

* Same signals, controls, target, FM design and economics as H085/H086 (E101), on validation 2023–24 only, because the discovery
  partition lacks fee coverage. Stricter bar in place of the missing discovery stage: **pass = slope > 0 and NW t ≥ 2.0 with ≥ 12
  months having ≥ 15 coins**; fewer eligible months → inconclusive. A pass earns a single holdout run with t ≥ 1.65.
* **H085v validation (E101, 23 months 2023–24 with ≥ 15 coins, median 19): NOT SUPPORTED.** Fee-growth slope +3.80%/mo (NW t
  0.89; gate 2.0); 2023 +10.2%, 2024 −2.1%; joint with controls +7.33% (t 1.15). Tercile book +3.51%/mo (t 0.75), worst −27%.
* **H086v validation (19 months, median 16.5 coins): NOT SUPPORTED.** Cheapness slope +0.36%/mo (t 0.08); 2023 +14.9%, 2024 −8.1%;
  joint −0.32% (t −0.05). Tercile book +0.07%/mo (t 0.02).
* Disclosure: the validation run used E101's `all` mode, which also computed H084 on validation although H084 had already been
  rejected at discovery: +0.05%/mo (t 0.03, 24 months). Not a test; recorded so that no computed number is hidden.

## Note (2026-12-03): hack events considered, not registered
* DefiLlama protocol files list 62 hacks for 44 Binance-matched tokens (28 in 2018–22, 13 in 2023–24): too few for an event study
  with the lab's gates, so no hypothesis was registered. Only counts and dates were looked at.

## H087 — Retail-dominated coins (small average trade size) underperform (registered 2026-12-03, before computation)

* **Mechanism (Barber, Odean & Zhu 2009; Kumar 2009):** coins traded mainly in small tickets have a retail clientele that bids up
  attention and lottery-like assets; prices sit above value and drift down. Average trade size = USD volume / number of trades.
* **Design (E102):** monthly, `xs_panel.build(top_n=200, symbols="all")`, months with ≥ 20 coins. ATS = Σ quote volume / Σ trades
  over the 30 days before month start d (spot 1h `n_trades`). Target: next-month abnormal log return. Average trade size rises
  with liquidity, so **the primary is the ATS slope in a joint monthly FM on demeaned ranks of [log ATS, log 30-day volume]**,
  NW t (3); predicted > 0. **Gates:** discovery 2019-01..2022-12 t ≥ 2.0 → validation 2023–24 t ≥ 1.65 → holdout single run.
* **Secondary:** ATS alone; joint with volume, IVOL, log age, past 30-day return; by year.
* **Economics (A2):** each month the residual of rank(log ATS) on rank(log volume); top-minus-bottom quintile, simple returns,
  15 bp per unit turnover.

## H088 — A surge of retail trading (falling average trade size) precedes underperformance (registered 2026-12-03, before computation)

* **Mechanism:** an inflow of small traders (attention episode) lowers the average ticket; the attention premium then decays.
* **Design (E102):** ΔATS = log ATS over (d−30, d] − log ATS over (d−120, d−30]. **Primary:** FM slope on the demeaned rank of
  ΔATS alone, NW t (3); predicted > 0 (falling ticket size → lower returns). Same gates, months and economics (quintiles of ΔATS).
* **Secondary:** joint with log volume change over the same windows, IVOL, age, past return.

## H087–H088 discovery results (2026-12-03; E102, 48 months 2019–22, 131 coins/month; median average trade $248)

* **H087: REJECTED.** ATS slope joint with log volume +0.77%/mo (NW t 0.19); by year +13.4, −2.2, −8.0, +3.0%. ATS and volume
  rank-correlate 0.83. ATS alone −1.01% (t −0.36); full joint (volume, IVOL, age, past return) +1.14% (t 0.33). Residual-ATS
  quintile book −3.28%/mo (t −0.78), worst −154%. Validation not run.
* **H088: REJECTED (wrong sign).** ΔATS slope −1.88%/mo (t −1.01); joint −1.22% (t −0.52). Quintile book −0.85%/mo (t −0.47).
* Controls (not hypotheses): IVOL −6.2% (t −3.5), log age +5.2% (t 2.5), past 30-day return +4.9% (t 2.4) in the full joint model.
  The past-return coefficient is not tested further (H007 monthly momentum failed validation; this would be post-hoc).

## H089 — Futures term premium: Binance quarterly basis exceeds the perp funding later realized (registered 2026-12-03, before downloading full contract histories)

* **Mechanism:** leveraged longs who want to avoid funding uncertainty pay up for dated futures; arbitrage capital is limited, so
  the quarterly contract trades above the perp by more than the funding the perp then pays (a term premium, as in the variance
  premium — a premium for bearing basis risk, not alpha). Distinct from C001 (perp funding carry vs spot).
* **Data:** USD-M quarterly contracts BTCUSDT_YYMMDD and ETHUSDT_YYMMDD (all quarterly expiries available up to 2024-12-27),
  daily klines for every month of each contract's life; perp 1h closes and funding (already held).
* **Design (E103):** for each day d (00:00 UTC) and each live contract with τ = days to expiry in [14, 90]: carry P&L of short
  quarterly / long perp held to expiry, per unit notional, π = ln(Q_d/P_d) − ln(Q_T/P_T) − Σ perp funding over (d, T], where Q_T
  is the contract's last close and P_T the perp close at the same time; annualized π·365/τ. **Primary:** mean of the daily
  annualized π across days (BTC and ETH pooled; per day, the average over live contracts and coins) > 0, NW t with 90 lags
  (overlapping holding periods). **Gates:** discovery (expiry ≤ 2022-12-30) t ≥ 2.0 → validation (expiry 2023-03..2024-12)
  t ≥ 1.65. The carry family's holdout is spent (HO5): a pass goes to prospective scoring, not the holdout.
* **Secondary:** per-contract entry at τ nearest 60 days (independent observations: mean, median, worst); BTC vs ETH; the share of
  π explained by basis vs funding; a conditional version (sign of basis_ann − trailing 30-day funding_ann).
* **Economics:** 4 legs × 5 bp taker = 20 bp per round trip charged once per contract cycle in the per-contract statistic.
* **H089 discovery (E103; 16 contracts, BTC and ETH quarterlies expiring 2021-03..2022-12; 1,137 contract-days, 569 days):
  REJECTED.** Mean annualized basis +9.76% vs realized perp funding to expiry +10.34%; term premium −1.10%/yr (NW(90) t −0.74), 45%
  of days positive; BTC +0.41% (t 0.37), ETH −2.53% (t −0.95). Per contract at τ ≈ 60 days (net of 20 bp): mean −0.91%, median
  −0.20%, worst −6.58% (the 2021-03 contracts, when funding ran at 68–80%/yr against a 19–32% basis), hit 44%, t −1.49. Conditional
  sign rule −0.47%/yr (t −0.55). The quarterly basis is an unbiased forecast of perp funding. Validation not run.
  **Implementation note (bug fixed before any verdict):** the first run matched each contract's final daily close (the 08:00 UTC
  settlement on expiry day) with the perp price at the next 00:00, a 16-hour mismatch that produced spurious numbers (term premium
  −10.5%/yr, t −0.97); those numbers are void. The registered design ("P_T the perp close at the same time") is what the fixed code
  implements: Q_T = settlement close, P_T = perp close at expiry 08:00 UTC.

## Note (2026-12-03): data probes, nothing registered
* `liquidationSnapshot` files are not in the public archive (404 for um/cm daily and monthly); only 8 perp-first spot listings exist
  in 2023–24. Neither supports a test.

## H090 — Robustness: the pump reversal is not the new-listing drift in disguise (registered 2026-12-03, before computation)

* **Question:** H078 events could cluster in recently listed coins, whose 60-day fade (H030) is already known. If the reversal is
  a separate effect, it must appear in coins listed long ago.
* **Design (E104):** E095 events (discovery, validation; the H078 holdout events are not re-read). Coin age at the event hour =
  time since the symbol's first spot bar. **Primary:** events with age > 365 days: event-mean CAR h+2..h+73 < 0 and daily-mean NW t
  (3) ≤ −2.0 in discovery and ≤ −1.65 in validation (both required). Secondary: age ≤ 62 days, 62–365 days; share of events by
  age bucket. This is a robustness check of an already-replicated effect (the overall H078 numbers are known); the age split
  itself has not been computed.

## H091 — Design study: a combined book of the three event shorts (registered 2026-12-03, validation 2023–24 only, before computation)

* **Strategies (validation trades already computed):** P007 listing short (E044 `short_net`, simple, net), P006 unlock short
  (E038 shortable events, −(e^{CAR(−5,+5)} − 1) − 30 bp; an approximation because E038 stores log CARs), P013 pump short (E096
  `pnl`, simple, net, with funding).
* **Book (E104):** each strategy's monthly return = mean P&L of the trades entered that month (0 if none); combined = equal
  weight of the three. Report each strategy's and the combined monthly mean, t, Sharpe, worst month, pairwise correlations.
  **Descriptive decision rule:** the combined book is "diversifying" if its Sharpe exceeds the best single strategy's and its
  worst month is milder than the worst single strategy's. No holdout or prospective claim is made here (each family's holdout
  is spent; P006/P007/P013 are scored separately).

## H090–H091 results (2026-12-03; E104)

* **H090: PASS (robustness).** Pump reversal in coins listed > 365 days before the event: discovery −8.63% (median −9.86%, t −3.92,
  998 events, 53% of all), validation −8.30% (t −9.81, 883 events, 88% of all). 62–365 days: −7.21% (t −8.71) / −8.25% (t −3.77);
  ≤ 62 days: −8.21% (t −5.23, 99) / −2.77% (t −0.42, 12). The reversal is not a by-product of the new-listing fade (H030).
* **H091 (design, validation 2023–24): NOT DIVERSIFYING.** Monthly book, each strategy's month = mean P&L of trades entered:
  listing short −8.98%/mo (Sharpe −0.39, worst month −300%: the 2023-10/11 entries include ORDI, a −396% trade), unlock short
  +0.82%/mo (t 0.74, Sharpe 0.52, worst −12.2%), pump short +2.04%/mo (t 1.89, Sharpe 1.41, worst −8.3%); combined −2.04%/mo
  (Sharpe −0.27, worst −99.6%). Correlations −0.27 to 0.19. Per trade the listing short averaged +2.66% (median +27.4%), so the
  failure is sizing: a month with one or two listings puts the whole sleeve on a coin that can rise 5×. Design conclusion
  (not a test): any listing-short sleeve needs a fixed small notional per name (H059: ≤ $100k) and many names before it can sit
  beside other sleeves; P006/P007/P013 continue to be scored separately.

## H092 — Pump-short timing chosen on discovery, tested once on validation (registered 2026-12-03, before computing any discovery perp trade)

* **Motivation:** H078-S lost about 3 points per trade to funding and to the perp re-pricing before entry. Waiting longer may cost
  less funding but leave less reversal. The choice must be made without the validation data already seen for H078-S.
* **Design (E105, E096 rules otherwise):** grid of entry delay e ∈ {1, 6, 24} hours (short at the perp close of bar h+e) × holding
  period L ∈ {24, 72} hours; BTC-spot hedge, funding, 50 bp round trip. **Selection:** on discovery (2020–22 perp events, E095),
  the configuration with the highest monthly NW t (2 lags) among those with positive mean; ties → shorter delay. **Test:** that
  single configuration on validation 2023–24: mean > 0 and monthly NW t ≥ 2.0. A pass → prospective P015 (family holdout spent);
  P013 continues unchanged either way. All six discovery cells are reported.

## H093 — Volume collapse precedes underperformance (delisting risk) (registered 2026-12-03, before computation)

* **Mechanism:** Binance reviews and delists tokens whose trading activity withers; a collapse in volume raises delisting risk,
  and holders who cannot sell on Binance later must sell first. Neglect may also mean no buyers. Prediction: negative abnormal
  returns over the following 30 days.
* **Design (E106):** daily spot quote volume (sum of hourly). Event day d: mean daily volume over (d−7, d] < 0.15 × median daily
  volume over (d−187, d−7] (≥ 150 days present); coin age ≥ 365 days; BTC/ETH/stables excluded; first event per coin per 90 days;
  **cluster rule:** days with ≥ 5 qualifying coins are excluded and counted. CAR = Σ (coin − BTC) daily log returns over (d, d+30];
  if the coin's series ends inside the window, the window is truncated at the last price (counted). **Primary:** event-mean
  CAR < 0 and daily-mean NW t (30 lags) ≤ −2.0 in discovery 2018–22 → validation 2023–24 (t ≤ −1.65) → holdout single run.
* **Secondary:** share of events whose series ends within 90 days (delisting proxy) vs a matched placebo of random coin-days with
  normal volume; perp-listed subset; simple abnormal return (A2, descriptive); by year.
* **H092 discovery grid (E105, 322 perp pump trades 2020–22, 31 months):** per-trade mean / monthly t — delay 1 h: hold 24 h
  −1.85% / −0.74 (worst −448%), hold 72 h −0.15% / +0.58; delay 6 h: −0.35% / +0.28, −0.06% / +0.24; delay 24 h: +0.02% / +0.50
  (worst −49.5%), −0.60% / −0.54. Medians +0.7% to +4.3%, hit 54–62%. Funding −0.01% to −0.28% per trade. The perp short had no
  edge in discovery in any cell. **Selected by the rule: delay 24 h, hold 24 h** (only cell with a positive mean). Validation next.
* **H092 validation (selected delay 24 h / hold 24 h, 338 trades 2023–24): FAIL.** Mean +0.37%/trade, median +0.87%, hit 56.8%,
  worst −47.7%, funding −0.21%; monthly mean +0.66%, NW t 1.24 (gate 2.0). No P015. Side observation from the discovery grid: the
  H078-S configuration itself (delay 1 h, hold 72 h) was flat in 2020–22 (−0.15%/trade, monthly t 0.58); its positive validation
  result (+2.38%) stands alone, which lowers the prior for P013.
* **H093 discovery (E106; only 31 events in 30 coins 2018–22; 7 cluster-day events excluded; 1 window truncated by a series end):
  REJECTED.** CAR (d, d+30] +0.36%, median +0.37%, t 0.25; with perp +1.31% (n 11), without −0.16% (n 20). Series ending within
  90 days: 3.2% of events vs 3.4% of 771 placebo coin-days with normal volume — volume collapse does not flag delisting in this
  universe (which under-represents delisted coins). Simple abnormal +3.8% (t 1.04). Low power; validation not run.

## H094 — Coinbase premium (US demand) predicts BTC returns (registered 2026-12-03, before downloading Coinbase data)

* **Mechanism:** Coinbase is the main venue of US institutions and US retail; when its BTC-USD price sits above Binance's
  BTCUSDT, US buyers are paying up, and that demand persists for days ("Coinbase premium" in market commentary).
* **Data (new):** Coinbase Exchange public daily candles, BTC-USD (2017-01..2024-12), fetched through the in-app browser (the
  shell cannot reach api.exchange.coinbase.com); stored with provenance. No USDT/USD series is available for the whole period, so
  the premium is z-scored against its own 30-day history, which removes slow USDT/USD drift.
* **Design (E107):** m(d) = log(Coinbase close / Binance BTCUSDT close), both at 00:00 UTC d. z(d) = (m − mean)/std over the previous
  30 days (≥ 20), clipped ±4. Target: BTCUSDT log return d → d+7. **Primary:** daily OLS of the target on z, HAC t (7 lags);
  predicted > 0. **Gates:** discovery 2018-01..2022-12 t ≥ 2.0 → validation 2023–24 t ≥ 1.65 → holdout single run (would need
  Coinbase 2025–26 data, fetched only then).
* **Secondary:** 1-day target; raw m; ETF era (2024-01-11 on) within validation; by year.

## H095 — Altcoins outperform BTC on weekends (retail attention) (registered 2026-12-03, before computation)

* **Mechanism:** retail participation rises on weekends while institutional BTC flow pauses; retail favours altcoins, so the
  equal-weight alt basket beats BTC on Saturdays and Sundays and gives some back on weekdays.
* **Design (E108):** daily panel `xs_panel.build(top_n=50, symbols="all")`; EW basket of the 50 alts (point-in-time universe) minus
  BTC, daily log return of day d (00:00 → 00:00 UTC). Weekend days = Saturday and Sunday. **Primary:** mean(alt − BTC | weekend) −
  mean(alt − BTC | weekday) > 0; t from a regression of the daily spread on a weekend dummy, HAC (5 lags). **Gates:** discovery
  2019–22 t ≥ 2.0 → validation 2023–24 t ≥ 1.65 → holdout single run.
* **Secondary:** Monday separately; top-51..200 alts; by year. **Economics:** long alts / short BTC Friday 00:00 → Monday 00:00
  only, 15 bp round trip per weekend.
* **H095 erratum (2026-12-03, before any computation):** the economics hold Saturday 00:00 → Monday 00:00 UTC (the two weekend
  days as defined), not "Friday 00:00", which would include Friday.

## H094–H095 discovery results (2026-12-03)

* **Coinbase data (H094):** 2,588 daily BTC-USD closes (2017-12-01..2024-12-31 candles) fetched via the in-app browser, rounded to
  whole USD (≤ 1.4 bp rounding at 2019 prices vs a premium s.d. of 57.5 bp), transcribed to `data/raw/coinbase/`, count and two
  checksums verified against the browser copy; the 2025-01-01 candle was dropped unused. Provenance in `other.jsonl`.
* **H094 discovery (E107, 1,813 days 2018–22; premium mean −5.9 bp, s.d. 57.5 bp): REJECTED (narrowly).** 7-day slope +63.2 bp per
  s.d. (HAC t 1.94; gate 2.0); 1-day +17.2 bp (t 2.43); raw premium t 1.57; by year t +1.83, +0.52, −0.53, +0.73, +1.23.
* **H095 discovery (E108, 1,460 days 2019–22): REJECTED.** Weekend minus weekday alt−BTC spread +22.1 bp/day (HAC t 1.36), positive
  every year (t 0.91, 1.52, 0.05, 0.57); weekend −7.3 vs weekday −29.3 bp/day; Monday −40.8 bp (t −1.65); alts 51–200 +17.9 bp
  (t 0.98). Weekend trade (simple, 15 bp) −23.9 bp/weekend (t −1.03), hit 46%. Validation not run.

## H094b — Coinbase premium predicts the next day's BTC return (registered 2026-12-03, post-hoc from H094 discovery; validation untouched)

* Same z-scored premium as H094 (E107); target: BTCUSDT log return d → d+1; HAC t (2 lags). Post-hoc (the 1-day secondary was
  the strongest discovery statistic, t 2.43), so one validation test: **pass = slope > 0 and t ≥ 1.65** on 2023–24. A pass earns a
  single holdout run only after Coinbase 2025–26 data are fetched for that purpose.
* Economics (reported either way): long BTC for the next day when z > 1, short when z < −1, flat otherwise; 10 bp per position change.
* **H094b validation (E107, 724 days 2023–24; premium mean +1.8 bp, s.d. 8.3 bp): PASS.** Next-day slope +19.98 bp per s.d. (HAC t
  **2.22**); 7-day +77.4 bp (t 1.82); raw premium (7-day) t 2.17; by year (7-day) 2023 t 0.76, 2024 t 2.08; ETF era (2024-01-11 on,
  7-day) t 2.14. Trade (long next day if z > 1, short if z < −1, 10 bp per change): +32.4%/yr, Sharpe 1.02, in market 33.8% of days.
* **H094b holdout plan (fixed before any 2025–26 Coinbase data are fetched):** fetch Coinbase BTC-USD daily candles 2024-11-01..
  2026-10-31 through the in-app browser (Nov–Dec 2024 only to seed the 30-day z window), same encoding and checksum verification;
  Binance BTCUSDT 1h from `data/holdout` (access logged). Single run of E107 `holdout`: days 2025-01-01..2026-10-24. **Pass = next-day
  slope > 0 and HAC t (2) ≥ 1.65.** Trade economics reported either way. A pass → prospective registration; a fail → closed.
* **H094b holdout (E107, single run 2026-12-03, access logged; 662 days 2025-01-01..2026-10-24; premium mean −2.5 bp, s.d. 6.2 bp):
  FAIL → closed.** Next-day slope +4.94 bp per s.d. (HAC t 0.62; gate 1.65). Trade +6.7%/yr, Sharpe 0.22, in market 41.8%.
  Descriptive: 7-day slope +49.7 bp (t 1.55); by year (7-day) 2025 t 0.20, 2026 t 1.95. Coinbase 2025–26 data: 729 candles fetched
  for this run only (count and checksums verified). The premium has shrunk (s.d. 57 bp in 2018–22, 8 bp in 2023–24, 6 bp in 2025–26).

## H096 — "Coinbase effect": coins already on Binance fade after they start trading on Coinbase (registered 2026-12-03, before fetching listing dates)

* **Mechanism:** a Coinbase listing is anticipated (roadmap posts, announcements days ahead), so buyers front-run it; once US
  retail access arrives the anticipated demand is in the price and early buyers sell ("buy the rumour, sell the news"). The listing
  date is public in advance, so a fade after it would be tradable.
* **Data (new):** Coinbase Exchange product list and, for each USD product, the date of its first daily candle (first trading day),
  found through the in-app browser. Events: coins whose Binance USDT spot series starts ≥ 60 days before the Coinbase first day.
* **Design (E109):** day 0 = Coinbase first trading day (UTC). CAR = Σ (coin − BTC) daily log returns on Binance over days +1..+30
  (close of day 0 → close of day 30). **Primary:** event-mean CAR < 0 **and** NW t (lags 5) of event-day means ≤ −2.0 in discovery
  (day 0 ≤ 2022-11-30) → validation 2023-01..2024-11 (t ≤ −1.65) → holdout single run. Cluster rule: days with ≥ 5 listings are
  kept (batch listings are the norm) but the t uses event-day means.
* **Secondary:** run-up days −10..0; days +1..+5; perp-listed subset; simple abnormal return (A2, descriptive).
* **Economics (perp subset):** short the Binance perp at the close of day 0, cover at day 30, BTC-hedged, 30 bp round trip plus
  funding: mean, median, worst, hit.
* **H096 data:** first Coinbase Exchange trading day for 284 USD products whose base trades on Binance (in-app browser; earliest
  daily candle; `data/raw/coinbase/coinbase_usd_first_day.txt`, hash verified). Caveat: Coinbase's retail app sometimes listed a
  coin before the Exchange order book; the Exchange first day is used throughout.
* **H096 discovery (E109, 90 events 2019–22 on 60 listing days; 67 skipped: Binance history < 60 days or missing prices): PASSES
  the discovery gate.** CAR +1..+30 vs BTC −10.60%, median −12.34%, 70% negative, NW t **−2.56** (event-day means). Days +1..+5
  −3.49% (t −0.95). Run-up −10..0 **+23.73%** (t 5.49). By year 2019 −10.2% (n 5), 2020 −24.0% (9), 2021 −4.6% (41), 2022 −14.3%
  (35). **Money:** simple abnormal −4.73% (t −0.48, right tail); perp-subset short (47, BTC-hedged, funding, 30 bp) −0.79%/trade
  (median +9.14%, hit 72.3%, worst −326.7%). Validation 2023–24 (t ≤ −1.65) runs once after this commit.
* **H096 validation (E109, 15 events on 12 listing days 2023-01..2024-11; 23 skipped): PASS.** CAR +1..+30 −25.33%, median −25.35%,
  86.7% negative, NW t **−6.31**; days +1..+5 −8.37% (t −5.29); run-up +21.68% (t 2.91); 2023 −28.8% (9), 2024 −20.1% (6). Simple
  abnormal −20.88% (t −8.63). Perp short (9): +14.65%/trade, median +13.91%, worst −11.3%, hit 77.8%, t 2.42. Small sample. The
  holdout (listing days 2025-01-01..2026-09-30) runs once after this commit; pass = mean < 0 and t ≤ −1.65.
* **H096 holdout (E109, single run 2026-12-03, access logged; 28 events on 23 listing days 2025-01..2026-09; 50 skipped): FAIL →
  NOT REPLICATED.** CAR +1..+30 −13.85%, median −16.98%, 78.6% negative, but NW t **−1.19** (gate −1.65): a few listing days carried
  large positive moves. Days +1..+5 −7.63% (t −5.91, secondary); run-up +2.49% (t 0.10: the pre-listing run-up vanished).
  Simple abnormal −4.80% (t −0.25). Perp short (28): +1.03%/trade, median +11.1%, hit 78.6%, worst −189.1%. Same sign in all three
  partitions (−10.6%, −25.3%, −13.9%), so the fade is forward-scored as P015 (statistical), not claimed.

## H097 — Net exchange inflows predict lower BTC returns (registered 2026-12-03, before fetching any flow values)

* **Mechanism:** coins are moved onto exchanges to be sold; a burst of net inflow is supply arriving at the order books before it
  is executed, so prices should fall over the following days. The claim is common in on-chain commentary; it is tested here as
  a pre-registered time-series prediction.
* **Data (new):** Coin Metrics Community API (public, no key), daily `FlowInExUSD`, `FlowOutExUSD`, `CapMrktCurUSD` for `btc`
  and `eth` (catalog checked: 2011/2015 → 2026-12-01; only these two assets carry flows). Prices: Binance BTCUSDT / ETHUSDT spot.
  **Caveat:** Coin Metrics' exchange-address labels are the current vintage (revised backwards as addresses are attributed),
  so the series is not point-in-time; any positive result is an upper bound.
* **Signal:** NF(day) = (FlowIn − FlowOut) / CapMrkt. At t = 00:00 UTC of day D the signal uses day D−2 (one extra day for
  publication). z = (NF − trailing 90-day mean) / trailing 90-day s.d. (min 60 obs, past only), clipped ±4.
* **Primary:** OLS of the BTC 7-day forward log return (t → t+7d) on z, HAC (7 lags): slope < 0 **and** t ≤ −2.0 in discovery
  (t from 2018-01-01 to 2022-12-24), **and** the ETH slope (same design, ETH flows → ETH return) negative. Validation
  2023-01-01..2024-12-24: BTC t ≤ −1.65 and ETH slope < 0. Holdout 2025-01-01..2026-10-24: single run, same gate.
* **Secondary:** 1-day horizon (HAC 2); raw inflow share alone; by year.
* **Economics (descriptive, simple returns):** each day hold −sign(z) of BTC when |z| > 1, else flat; 10 bp per unit of
  position change; annualized mean and Sharpe.

## H098 — Capital-gains overhang (on-chain MVRV) predicts the cross-section of coin returns (registered 2026-12-03, before fetching any MVRV values)

* **Mechanism (Grinblatt & Han 2005, disposition effect):** holders sitting on gains sell too early and holders sitting on
  losses hold too long, so prices of coins with large unrealized gains underreact to good news and keep rising; coins whose
  holders are under water face supply from break-even sellers. On-chain data measure the aggregate cost basis directly:
  MVRV = market cap / realized cap (each coin valued at the price it last moved). Prediction: **high log MVRV → higher next-month
  return.** (On-chain folklore reads high MVRV as overvaluation, i.e. the opposite sign; a significant negative slope is recorded
  as REJECTED (wrong sign) and could only be pursued as a newly registered validation-only variant at t ≥ 2.0.)
* **Data (new):** Coin Metrics Community API daily `CapMVRVCur` (and `CapMrktCurUSD`, stored for later use) for every asset
  the catalog lists with MVRV. **Universe:** native assets only (no `_chain` suffix), excluding stablecoins and wrapped or
  gold tokens (usdt, usdc, busd, dai, gusd, pax, husd, usdk, sai, paxg, xaut, wbtc, weth, hbtc, renbtc, wnxm); ticker =
  upper(asset) + USDT, and it must be in the point-in-time top-200 Binance spot universe (`xs_panel.build`) at the month start.
  Same non-point-in-time caveat as H097 (realized cap is recomputed from chain history, which is fixed, so the bias is smaller).
* **Design (E111):** month start d; CGO = log MVRV of day d−2. Return = next-month log return minus the universe equal-weight
  mean (as E101). **Primary:** Fama–MacBeth slope on the demeaned rank of CGO, months with ≥ 15 coins, NW(3) t: slope > 0 and
  t ≥ 2.0 in discovery (month starts 2019-01..2022-12, at least 6 such months) → validation 2023-01..2024-12 (t ≥ 1.65) → holdout
  single run.
* **Secondary:** joint FM with 1-month return, 12-1 month return, idiosyncratic volatility and log age (is it just momentum?);
  tercile long–short book in simple returns with 15 bp per unit turnover; by year; BTC's own MVRV path (descriptive only).
* **H097 discovery (E110, 2018-01..2022-12, Coin Metrics flows fetched 2026-12-03): REJECTED.** BTC 7-day slope −28.6 bp per s.d.
  of net inflow (HAC t **−0.88**; gate −2.0); ETH +3.0 bp (t 0.07). 1-day: BTC −10.7 bp (t −1.09), ETH −7.7 bp (t −0.49). Inflow
  alone BTC t −0.48. By year (BTC) 2018 −0.34, 2019 −0.18, 2020 +1.54, 2021 −2.77, 2022 −1.97: negative only in 2021–22. Descriptive
  trade: BTC +9%/yr (Sharpe 0.29), ETH −32%/yr (Sharpe −0.66). No validation run.
* **H098 discovery (E111, 39 months with ≥ 15 coins, median 36 coins, 2019–22): REJECTED.** FM slope on CGO rank −0.99%/month
  (NW t **−0.79**; prediction > 0, gate 2.0). By year 2019 +5.2, 2020 −3.1, 2021 +1.4, 2022 −2.9. Joint with 1-month and 12-1
  month return, IVOL and age: +0.03% (t 0.01): MVRV carries nothing beyond past returns (rank corr with 12-1 month return +0.39).
  Tercile book +0.10%/month (t 0.04). Neither sign is significant, so no variant is registered.

## H099 — "Upbit effect": coins already on Binance fade after their first Upbit KRW trading day (registered 2026-12-03, before fetching listing dates)

* **Mechanism:** a cross-venue replication of the listing-fade mechanism behind H096 with a different clientele. Korean retail
  reaches a coin in won only once Upbit opens its KRW market; listings are announced minutes to days ahead and famously spike the
  coin's price on every venue. If the spike is demand pulled forward (attention, front-running) rather than news about value, the
  coin should lag BTC afterwards.
* **Data (new):** Upbit public API through the in-app browser (the shell cannot reach it): current market list and, per KRW
  market, the date of its first daily candle (00:00 UTC days), found by bisection on the `to` parameter.
  **Survivorship caveat:** only markets listed on 2026-12-03 are visible; coins Upbit later delisted (typically poor performers)
  are missing, which biases *against* a fade.
* **Events:** day 0 = first KRW candle day, day 0 ≥ 2018-01-01 (the October 2017 launch batch is not a listing event); base
  trades on Binance USDT spot with ≥ 60 days of history before day 0; stablecoins excluded.
* **Design (E112, same as E109):** CAR = Σ (coin − BTC) Binance daily log returns, days +1..+30. **Primary:** event-mean CAR < 0
  and NW t (5 lags) of event-day means ≤ −2.0 in discovery (day 0 ≤ 2022-11-30) → validation 2023-01..2024-11 (t ≤ −1.65) →
  holdout 2025-01..2026-09 single run.
* **Secondary:** listing-day move (day 0 vs BTC); run-up days −10..−1; days +1..+5; events without a Coinbase first day within
  ±30 days (separates from H096); simple abnormal return (A2).
* **Economics (perp subset):** short the Binance perp at the close of day 0, cover at day 30, BTC-hedged, 30 bp round trip plus
  funding: mean, median, worst, hit.

## H100 — Pairs trading (distance method) among liquid coins (registered 2026-12-03, before any computation)

* **Mechanism (Gatev, Goetzmann & Rouwenhorst 2006):** coins that have moved together (same sector, same investor base) are
  near-substitutes; a temporary divergence driven by uninformed flow or a liquidity shock reverses, and whoever supplies the
  liquidity (buys the laggard, shorts the leader) is paid for it. Limits: shorting needs a perp, divergences can be permanent
  (hacks, unlocks, delistings), and the spread can widen further before converging.
* **Data:** Binance USDT spot daily closes (`xs_panel.build`, top-50 by 30-day volume, BTC excluded, age ≥ 60 days).
* **Design (E113):** a new portfolio at each month start d. **Formation** (d − 180 days, d]: coins in the top-50 universe at d
  with complete returns over the window; normalized price = cumulative simple-return index (1 at the start); distance =
  Σ (P_i − P_j)²; the **10 pairs** with the smallest distance (a coin may be in several pairs); σ = s.d. of P_i − P_j over the
  window. **Trading** (d, d + 90 days]: prices renormalized to 1 at d; when the spread exceeds 2σ at a daily close, at the
  **next** close go long the lower coin and short the higher, $1 each, buy-and-hold; close at the next close after the prices
  cross (spread changes sign), reopen on a new divergence; all open trades close at the end of the window; a coin that stops
  trading closes at its last price. **Return on committed capital** = Σ pair daily P&L / 10; each calendar month's return is
  the mean over the (up to three) active portfolios.
* **Primary:** mean monthly gross return > 0 and NW(3) t ≥ 2.0 in discovery (portfolios formed 2019-07..2022-09; trading
  ends ≤ 2022-12-31) → validation (formed 2023-01..2024-09) t ≥ 1.65 → holdout (formed 2025-01..2026-07) single run.
* **Secondary:** number of trades, share converging before the window ends, mean days open, by year.
* **Economics (simple returns):** 10 bp per leg per side (40 bp per round-trip pair trade) charged at open and close; perp
  funding not modeled (both legs pay/receive roughly offsetting funding; reported as a limitation); net monthly mean, Sharpe,
  worst month.
* **H100 discovery (E113, 39 portfolios formed 2019-07..2022-09, ~44 candidate coins each, 546 trades): REJECTED.** Mean monthly
  gross return on committed capital −1.76% (NW t **−0.68**; gate +2.0), 58.5% of months positive, worst month −87%; net of 40 bp
  per round trip −1.94% (Sharpe −0.45). By year 2019 +0.39, 2020 +0.57, 2021 −8.63, 2022 +2.00 (%/month). Only 48.5% of trades
  converged inside 90 days (mean 34 days open). The portfolio formed 2020-12-01 lost 217% of committed capital: shorts in MATIC
  (×11.9 in 90 days) and BNB (×6.7) after they diverged from their pair. Pairs drawn mostly from the old large caps (BCH, EOS, LTC,
  DASH, ETC). Same short-tail failure as H009-S/H011-S; no validation run.

## H101 — Market-wide liquidation cascades rebound: buy the altcoin basket after a crash hour (registered 2026-12-03, before any computation)

* **Motivation and contamination (disclosed):** H079b's holdout run showed that the 10 Oct 2025 market-wide cascade rebounded
  (+19% in 72 hours over 290 coins). That observation came from the holdout, so **H101's holdout is contaminated and will not be
  used**; a pass in discovery and validation leads to a prospective registration, not a holdout run.
* **Mechanism:** in a market-wide cascade, leveraged longs are liquidated at any price across all coins at once; the selling is
  forced and uninformed, so the basket overshoots and recovers as liquidity providers return (Brunnermeier–Pedersen liquidity
  spirals). Unlike coin-specific crashes (H079: continuation), the news content of a market-wide forced sale is small.
* **Data:** Binance USDT spot 1h closes; universe = daily top-100 by 30-day volume (`xs_panel.build(top_n=100)`, BTC excluded).
* **Design (E114):** basket hour return M_h = equal-weight mean of hourly log returns of universe coins (universe of the UTC day
  of h), hours with ≥ 30 coins. **Crash hour:** M_h ≤ −4%. Clustering: the first crash hour opens an event; later crash hours
  within 72 hours belong to it. **Outcome:** CAR72 = Σ M over hours h+2..h+73 (skip one hour, as H078).
* **Primary:** mean CAR72 > 0 and t = mean / s.d. × √n ≥ 2.0 over events in discovery (2018-01-01..2022-12-28), at least 8
  events (fewer = insufficient) → validation 2023-01..2024-12 (t ≥ 1.65, at least 4 events; fewer = inconclusive) → prospective.
* **Secondary:** CAR72 minus the partition's unconditional mean 72-hour basket return; BTC over the same window; the h+1 hour;
  CAR24; thresholds −3% and −5% (descriptive).
* **Economics (simple returns):** buy the equal-weight top-100 spot basket at the close of h+1, sell at h+73, 20 bp round trip;
  mean, median, worst, hit.
* **H101 discovery (E114, 96 crash-hour events 2018–22, basket ≤ −4% in an hour): REJECTED.** CAR72 (h+2..h+73) −0.34%, median
  +1.99%, 58% positive, worst −56% (LUNA, May 2022), t **−0.23**; minus the unconditional 72-hour basket return (−0.51%): +0.16%
  (t 0.11). h+1 +0.07% (t 0.36); BTC −0.06% (t −0.06). Thresholds −3% (157 events) t −0.21, −5% (55) t −0.04. Simple-return basket
  trade net of 20 bp +1.11% per event (t 0.81, worst −43%). Most cascades bounce a little; the ones that are the start of a crash
  (May 2021, Jan 2022, LUNA, FTX) keep falling and cancel the rest. No validation run; no prospective registration.

## H102 — Korean relative premium: coins bid up on Upbit relative to Binance underperform on Binance next week (registered 2026-12-03, before fetching any Upbit prices)

* **Mechanism:** Korean retail trades on Upbit in won; capital controls keep the won side partly segmented, and Upbit often halts
  deposits of a coin during a frenzy, so a coin-specific Korean demand shock shows up as a premium of that coin's KRW price over its
  Binance price, beyond the market-wide "kimchi premium". Measuring each coin relative to BTC on both venues removes the FX rate and
  the aggregate premium. If the shock is attention-driven overreaction that also lifts the global price (the "Upbit pump"), the
  coin should lag on Binance in the following week. (A positive slope, Binance catching up, would be recorded as REJECTED, wrong
  sign.)
* **Data (new):** Upbit KRW daily candles (00:00 UTC days; close = `trade_price`) for KRW markets whose base trades on Binance USDT
  spot, fetched through the in-app browser; Binance spot daily closes (`xs_panel`). Same survivorship caveat as H099 (only markets
  listed on 2026-12-03).
* **Signal:** KP_i(D) = ln(KRW_i / KRW_BTC) − ln(USDT_i / USDT_BTC) at the close of UTC day D (Upbit candle D ↔ Binance close at
  D+1 00:00). Abnormal premium AKP = KP − its own trailing 30-day median (days D−30..D−1, ≥ 20 obs), so persistent structural gaps
  (e.g. long withdrawal halts) do not load. Coins with |KP| > 50% that day are dropped (broken markets).
* **Design (E115):** weekly, at each Monday 00:00 UTC t: AKP of the day ending at t; return = Binance log return over (t, t+7 days]
  minus the mean of the week's sample. Universe: Binance top-200 (`xs_panel`) at t with an Upbit KRW price; weeks with ≥ 15 coins.
  **Primary:** Fama–MacBeth weekly slope on the demeaned AKP rank, NW(4) t: slope < 0 and t ≤ −2.0 in discovery (weeks
  2018-01..2022-12) → validation 2023–24 (t ≤ −1.65) → holdout single run.
* **Secondary:** raw KP rank; next-day return (does Binance catch up within a day?); by year; top-minus-bottom quintile in simple
  returns, 20 bp per unit turnover (long-only legs reported separately, since shorting needs a perp).
* **H102 withdrawn before any data was fetched (2026-12-03).** Upbit is unreachable from the shell (connection reset for both curl and
  Python), and results from the in-app browser can only be handed back as text through tool output, which cannot carry daily prices
  for ~200 coins over eight years. No Upbit price was downloaded or looked at; the hypothesis stays open for a session with a direct
  data path.

## H103 — Wikipedia attention spikes precede underperformance (registered 2026-12-03, before resolving any article or fetching pageviews)

* **Mechanism (Barber–Odean attention-driven buying; Da, Engelberg & Gao 2011):** retail investors buy what grabs their attention;
  the buying lifts prices temporarily and reverses. Wikipedia pageviews measure attention outside the trading venue, unlike the
  volume-based H043 (rejected), so they separate "people looked" from "people traded".
* **Data (new):** Wikimedia pageviews REST API (en.wikipedia, all-access, user agent, daily, from 2015-07). **Article matching
  (fixed rule):** coin names = Upbit's `english_name` for KRW markets whose base trades on Binance USDT spot (same universe as H099).
  For each name N, the candidates "N (cryptocurrency)", "N (blockchain platform)", "N (blockchain)", "N (blockchain network)", "N"
  are tried in that order on the Wikipedia API with redirects resolved; the first that exists and carries a category containing
  "cryptocurrenc", "blockchain" or "Cryptocurrency" is the coin's article. Two coins resolving to the same article are both dropped.
  Pageviews are summed over the resolved article only.
* **Signal (E116):** at month start d, ASVI = ln(mean daily views over the 7 days before d) − ln(median of the 26 prior weekly means
  (weeks ending d−7 back to d−189)); coins need ≥ 20 of those weeks with views > 0 and a 7-day mean ≥ 10 views.
* **Primary:** Fama–MacBeth slope of the next-month log return minus the universe mean (Binance top-200, `xs_panel`) on the
  demeaned ASVI rank, NW(3) t, months with ≥ 15 coins: slope < 0 and t ≤ −2.0 in discovery (2019-01..2022-12; 2018 lacks enough
  coins on both venues) → validation 2023–24 (t ≤ −1.65) → holdout single run.
* **Secondary:** joint with 1-month return, abnormal volume (30-day vs prior 180-day quote volume), IVOL and age; next-week
  horizon (weekly FM, NW(4)); tercile book in simple returns, 15 bp per unit turnover.
* **H103 erratum (2026-12-03, before any pageviews were fetched):** the category test is applied case-insensitively ("cryptocurrenc"
  or "blockchain" anywhere in a category title); read literally, the registered strings would have missed pages filed only under
  "Category:Cryptocurrencies". Stablecoins are excluded from the name list (none is a Binance USDT base).
* **H099 data (2026-12-03):** first KRW daily candle for all 203 Upbit KRW markets whose base trades on Binance USDT spot (in-app
  browser, sequential bisection on `to`; `data/raw/upbit/upbit_krw_first_day.txt`, string hash 3951641388 verified after transfer).
  21 markets predate 2018 (launch batch, excluded). Some dates are relistings of the current market (e.g. UNI 2024-10-22, FIL
  2025-04-04): Upbit's first candle of the market as it exists now; kept as registered.
* **H099 discovery (E112, 18 events on 15 listing days 2018–22; 34 skipped for < 60 days of Binance history or missing prices):
  REJECTED.** CAR +1..+30 vs BTC **+2.39%** (median −6.36%, 61% negative, NW t **+1.03**; gate −2.0). Secondary: listing day 0
  +17.76% (t 2.42); run-up −10..−1 +3.93% (t 1.30); **days +1..+5 −8.60% (t −6.56, 83% negative)**; no Coinbase listing within ±30
  days in any event. Simple abnormal +8.75% (right tail). Perp short (12): −5.11%/trade, median +8.91%, worst −116.5%. By year 2018
  −23.5 (1), 2020 +1.7 (6), 2021 +5.7 (9), 2022 +2.4 (2). The 30-day fade is absent; the sharp five-day giveback after the
  listing-day spike is post-hoc and goes to H099b.

## H099b — Post-hoc: the Upbit listing-day spike gives back over days +1..+5 (registered 2026-12-03 after seeing H099 discovery; validation-only at the stricter gate)

* **Origin:** H099 discovery secondary (−8.60%, t −6.56, n 18) and the same pattern after Coinbase listings (H096 days +1..+5:
  −3.5%, −8.4%, −7.6%). Because it was found by looking, it gets one validation test at t ≤ −2.0 (not −1.65), then a holdout run.
* **Design (E112, unchanged events and code):** CAR = Σ (coin − BTC) Binance daily log returns, close of day 0 → close of day 5.
  **Validation** (day 0 2023-01..2024-11): mean < 0 and NW t (5 lags, event-day means) ≤ −2.0, at least 8 events (fewer =
  inconclusive). **Holdout** (2025-01..2026-09) single run, t ≤ −1.65.
* **Economics (reported, not gated):** short the Binance perp at the close of day 0, cover at the close of day 5, BTC-hedged,
  30 bp round trip plus funding; mean, median, worst, hit.
* **H099b validation (E112, 18 events on 18 listing days 2023-01..2024-11; 9 skipped): PASS.** Days +1..+5 vs BTC −6.64%, median
  −7.75%, 77.8% negative, NW t **−3.39** (gate −2.0). Listing day +15.95% (t 4.12); run-up +6.10% (t 1.97). Perp short 5 days (18,
  BTC-hedged, funding, 30 bp): +4.88%/trade, median +7.31%, hit 77.8%, worst −36.1%, t 1.60. Descriptive only (H099's primary
  already failed): CAR +1..+30 −12.07% (t −2.42). The holdout (listing days 2025-01-01..2026-09-30) runs once after this commit;
  pass = mean < 0 and t ≤ −1.65.
* **H099b holdout (E112, single run 2026-12-03, access logged — the log line reads "H099 final holdout test" because the label was
  fixed only afterwards; it is this H099b run; 46 events on 46 listing days 2025-01..2026-09; 48 skipped): PASS → REPLICATED.**
  Days +1..+5 vs BTC **−10.87%**, median −8.83%, 80.4% negative, NW t **−7.18** (gate −1.65). Listing day +23.14% (t 5.08); run-up
  +3.17% (t 0.99). **Perp short, 5 days** (44, BTC-hedged, funding, 30 bp): **+5.55%/trade**, median +3.38%, hit 70.5%, worst
  **−20.3%**, t 3.25. Descriptive: CAR +1..+30 −20.51% (t −4.90); 30-day perp short +7.04%/trade but worst −136%. Across the three
  periods the 5-day short made +2.87% (n 12), +4.88% (18), +5.55% (44), with worst trades −37%, −36%, −20%: the short window avoids
  the squeeze tail that sinks the 30-day version. Caveats: survivorship (only markets Upbit lists today, which biases against a
  fade); relistings included; event-time entry at the UTC close of the listing day assumes the listing is known by then.
  Forward test P016.
* **H099b descriptive split (after all tests, not a claim):** days +1..+5 by listing-day move above/below the partition median:
  discovery −9.8% / −7.5% (n 9 / 9), validation −7.2% / −6.1% (9 / 9), holdout −18.7% (23, all negative) / −3.1% (23, 61% negative);
  corr(day 0, days +1..+5) −0.52, −0.01, −0.46. The giveback is present in both halves and largest after big spikes; P016 reports this
  split descriptively.

## H104 — Cross-venue replication of H099b: Bithumb KRW listings give back within five days (registered 2026-12-03, before fetching any Bithumb date)

* **Motivation:** H099b (Upbit) replicated in its holdout. Bithumb, Korea's second exchange, is an independent venue with its own
  listing calendar; if the five-day giveback is a property of Korean retail listings generally, it should appear there too.
* **Data (new):** Bithumb public API through the in-app browser (unreachable from the shell): KRW market list and, per market whose
  base trades on Binance USDT spot, its first daily candle (Bithumb days are KST; `to` bisection as for Upbit).
  Day 0 = the calendar date of the first KST candle; the listing happens before 24:00 UTC of that date, so entry at the Binance UTC
  close of day 0 is after the event. Same survivorship caveat (markets listed on 2026-12-03 only).
* **Contamination control:** events within ±10 days of the same coin's Upbit KRW first day (H099 file) are **excluded**, since
  their returns were already seen through H099/H099b. Bithumb first days before 2018-01-01 are not events.
* **Design (E117 = E112 logic):** CAR = Σ (coin − BTC) Binance daily log returns, close of day 0 → close of day 5; Binance history
  ≥ 60 days before day 0. **Primary:** mean < 0 and NW t (5 lags, event-day means) ≤ −2.0 in discovery (day 0 ≤ 2022-11-30, ≥ 10
  events) → validation 2023-01..2024-11 (t ≤ −1.65, ≥ 8 events) → holdout 2025-01..2026-09 single run.
* **Secondary:** listing day move; CAR +1..+30; split by listing-day move above/below median. **Economics:** 5-day BTC-hedged
  perp short, funding, 30 bp round trip: mean, median, worst, hit.
* **H104 erratum (2026-12-03, while the date search was running, before any event return was computed):** early markets show the same
  first day (2018-09-20), which looks like the start of Bithumb's API history rather than a listing. Rule: the earliest first-candle
  date observed across all markets is treated as the data floor, and markets whose first candle falls on that date are not events
  (like the pre-2018 launch batch).
* **H103 data (2026-12-03):** the registered rule resolved 31 of 203 Upbit/Binance coins to an article; ETH and OP both resolved to
  "Ethereum" and were dropped, leaving 29 (`data/raw/wikipedia/coin_articles.txt`, hash 3702336222 verified). Pageviews downloaded
  for all 29 (`scripts/fetch_wiki_pageviews.py`).
* **H103 discovery (E116): NOT TESTABLE — insufficient coverage.** 0 months with ≥ 15 coins (median 4.5 coins/month in 2019–22).
  Cause: the pageviews API counts views of the exact current title only, and most coin articles were created or renamed recently
  (first views under the current title: ADA 2021-04, SOL 2021-09, AVAX 2021-12, TRX 2024-03, DOT 2024-09), so earlier attention sits
  under old titles. A redirect-aware version (summing views over every title that now redirects to the article) would need a new
  registration; not pursued this session. No return statistic was computed.
* **H104 data (2026-12-03):** first KRW daily candle (KST date) for all 293 Bithumb KRW markets whose base trades on Binance USDT
  spot (browser; `data/raw/bithumb/bithumb_krw_first_day.txt`, hash 3628600083 verified). 7 predate 2018. The data-floor concern of
  the erratum did not materialize (2018-09-20 occurs twice; real dates start 2018-04-06), so the rule excludes only pre-2018 markets.
* **H104 discovery (E117, 44 events on 42 days 2018–22; 31 skipped; 4 excluded as within ±10 days of the Upbit listing): REJECTED.**
  Days +1..+5 vs BTC −2.22% (median −4.52%, 66% negative, NW t **−1.09**; gate −2.0). Listing day **+2.05%** (t 1.40): Bithumb
  listings barely move the price, unlike Upbit's +16–23%, and without a spike there is little to give back (consistent with the
  H099b split). Above/below-median day-0 halves −1.04% / −3.40%. 5-day perp short (27) −5.67%/trade, worst −121%. Descriptive,
  not registered as primary: CAR +1..+30 −15.74% (t −3.30). No validation run.

## H105 — Capacity of the Upbit five-day giveback short (P016) from order-book depth (registered 2026-12-03, design study, before downloading depth for these events)

* **Question:** as H059/H070 for P016: how large can each 5-day perp short be before market impact eats its edge? Validation events
  only (E112 validation, 2023-01..2024-11, all 18 with a perp); the holdout is not read.
* **Events:** entry = sell the perp at 00:00 UTC of day 0+1 (close of the listing day; bid depth, first-hour median of that day's
  `bookDepth` curve); exit = buy at 00:00 UTC of day 0+6 (ask depth). Impact model identical to E077/E088 (linear-interpolated
  cumulative depth, single sweep; size beyond the depth at 5% = infeasible).
* **Frozen definition:** practical per-event capacity = largest Q in {$10k, 25k, 50k, 100k, 250k, 500k, 1M} with ≥ 90% of events
  feasible and mean round-trip slippage ≤ 100 bp (about a sixth of the validation mean edge of 6.6%). Edge after costs reported as
  −CAR(+1..+5) − 30 bp fees − slippage (log, descriptive). Sizing note for P016; scoring unchanged.
* **H105 result (E118, 18 of 18 validation events with depth on both days):** median notional within 1% at entry **$519k** on the bid
  (10th percentile $384k), $471k on the ask at exit. Round-trip slippage mean / median: $50k 10 / 10 bp; $100k 20 / 20 bp; **$250k
  51 / 50 bp**; $500k 108 / 103 bp (all feasible); $1M 148 / 162 bp (50% feasible). **Practical capacity (frozen rule) = $250k per
  event.** Log edge after 30 bp fees and slippage at $250k: mean +5.84% / median +7.08% (before: +6.64% / +7.75%). At the 2025–26
  listing rate (46 events in 21 months, ~26 a year) and the simple-return holdout mean (+5.6%/trade), $250k per event is roughly
  $0.35M a year before tail risk — a small book. P016 sizing note: $250k per event.

## H106 — Expensive leverage precedes BTC weakness: market-wide funding predicts lower BTC returns (registered 2026-12-03, before any computation)

* **Mechanism:** when perp longs pay high funding, leveraged demand is crowded; the marginal buyer is borrowing, and the position is
  vulnerable to liquidation cascades, so forward returns are lower (a time-series analogue of H004/H050, which tested funding in the
  cross-section). Common trader belief, never tested here directly; H020/H021 used high funding only as a regime gate.
* **Data:** Binance USDⓈ-M funding settlements (2020-01 onward in the archive), BTCUSDT spot closes.
* **Signals at t = 00:00 UTC each day:** F_btc = sum of BTCUSDT perp funding over (t − 7d, t], annualized (× 365/7); F_mkt = median
  across perps in the top-50 universe (`xs_panel`, BTC included) of the same 7-day sum. z = (F − trailing 180-day mean) / trailing
  180-day s.d. (min 120 obs, past only), clipped ±4.
* **Primary:** HAC(7) OLS of the BTC 7-day forward log return (t → t+7d) on z(F_btc): slope < 0 and t ≤ −2.0 in discovery
  (t from 2020-07-01, after the 180-day warm-up, to 2022-12-24) → validation 2023-01..2024-12-24 (t ≤ −1.65) → holdout single run.
* **Secondary:** z(F_mkt); raw annualized F_btc level (no z); 30-day horizon (HAC 30); equal-weight top-50 alt basket as the target;
  by year.
* **Economics (descriptive, simple returns):** hold −sign(z) of BTC when |z| > 1, 10 bp per unit change; annualized mean, Sharpe.
* **H106 discovery (E119, 907 days 2020-07..2022-12; BTC 7-day funding averaged 17.8% a year): REJECTED.** BTC 7-day slope **+12.8 bp**
  per s.d. of z(F_btc) (HAC t **+0.22**; gate −2.0). Market median funding z −3.7 bp (t −0.06); raw level t −0.33; 30-day horizon
  t +0.14. By year 2020 −0.79, 2021 −0.50, 2022 +0.11. Alt basket 7-day **+168 bp (t +2.26)**, the wrong sign: weeks after expensive
  BTC leverage were, if anything, better for alts (momentum in leverage-fuelled rallies, consistent with H020's ON regime).
  Descriptive trade +15.7%/yr, Sharpe 0.36. No validation run.

## H107 — Design: does the Upbit giveback start within the listing day? (registered 2026-12-03, before fetching listing hours)

* **Question:** H099b enters at the UTC close of the listing day. If the giveback begins as soon as the Upbit spike is in, an entry
  one hour after the listing captures more. Design study on E112 discovery + validation events only (holdout spent, not read).
* **Data (new):** listing hour L = the first 60-minute KRW candle of the market on Upbit (browser; one request per event market).
  Binance spot hourly closes.
* **Statistic:** intraday drift D = Σ (coin − BTC) Binance hourly log returns from the close of hour L+1 to 24:00 UTC of day 0
  (events with L ≤ 21:00 UTC so the window has ≥ 2 hours). **Primary:** pooled over discovery + validation events, mean D < 0 and
  event-level t ≤ −2.0 (events on the same day averaged first). If it passes, a prospective variant P017 (entry at L+1h) is
  registered; nothing about P016 changes.
* **Secondary:** distribution of L (UTC hour); spike size from the close of L−1 to the close of L+1; share of the day-0 move
  (close of day −1 → close of day 0) that is already reversed by the day-0 close.
* **H107 data:** first 60-minute KRW candle for the 36 discovery + validation event markets (browser, 36 requests;
  `data/raw/upbit/upbit_listing_hour_disc_val.txt`, hash 1057284725 verified). Listing hours 02–11 UTC (mode 07 UTC = 16:00 KST).
* **H107 result (E120, 36 events on 33 days, 2018–24): PASS (design).** Drift from the close of L+1 to 24:00 UTC of day 0 vs BTC
  **−3.19%**, median −3.03%, 88.9% negative, t **−3.19** (day-averaged). Same-day rise before the listing hour (day-0 open → close of
  L−1) +13.17%; spike L−1 → L+1 +6.87% (median +1.52%): most of the move comes between the announcement and the market opening.
  Median share of the day's peak gain reversed by the UTC close: 35.5%. Entry at L+1 through day 5: −10.81% vs −7.62% for the
  registered daily-close entry (same events). Holdout not read. → prospective variant **P017**.

## H108 — Mirror of H099b: an Upbit "investment warning" designation knocks the coin down on Binance, and the drop reverses within five days (registered 2026-12-03, after reading notice titles only, before extracting events or computing any return)

* **Mechanism:** H099b showed that a positive Korean retail shock (an Upbit listing) spills onto Binance and reverses within five
  days. If the channel is Korean retail flow rather than news about value, a negative shock should behave the same way: when Upbit
  designates a coin for "investment warning" (유의 종목 지정; delisting review), Korean holders dump it and the selling spills onto
  Binance, then reverses. **Competing prediction:** the warning is real news (delisting risk, project trouble) and coin-specific
  crashes continue (H079); a significant negative CAR is recorded as REJECTED (wrong sign).
* **Data (new):** Upbit announcements API (`api-manager.upbit.com/api/v1/announcements`, browser; 6,072 notices 2017-10..2026-12,
  titles seen, no prices looked at) and notice bodies for batch designations.
* **Events (fixed rule):** notices whose title contains "유의 종목 지정 안내", "유의종목 지정 안내" or starts with "Investment Warning",
  excluding extensions, releases, "maintained" notices and designations caused by a token swap or migration (e.g. NU→T). Tickers from
  the title's parentheses, else from the body (uppercase codes in parentheses). T = `first_listed_at`; day 0 = UTC date of T. Base on
  Binance USDT spot with ≥ 60 days of history before day 0; stablecoins excluded. Same coin within 60 days of an earlier event:
  first only.
* **Design (E121, E112 logic):** CAR = Σ (coin − BTC) Binance daily log returns, close of day 0 → close of day 5. **Primary:** mean
  > 0 and NW t (5 lags, event-day means) ≥ 2.0 in discovery (day 0 2019-01..2022-11, ≥ 8 events; fewer = insufficient) → validation
  2023-01..2024-11 (t ≥ 1.65, ≥ 6 events; fewer = inconclusive) → holdout 2025-01..2026-09 single run.
* **Secondary:** day-0 move; CAR +1..+30; intraday drift from T+1h to the day-0 UTC close (hourly). **Economics:** long the coin
  on Binance spot at the close of day 0, short BTC perp as hedge, exit day 5, 30 bp round trip: mean, median, worst, hit.
* **H108 data:** 93 initial designation notices 2019-02..2026-11 (title rule; 15 batch notices resolved from bodies;
  `data/raw/upbit/upbit_warning_designations.txt`, hash 4132221843 verified).
* **H108 discovery (E121, 15 events on 9 days 2019–22; 110 skipped, mostly coins not on Binance): REJECTED.** Days +1..+5 vs BTC
  **−0.34%** (median −2.26%, 40% positive, NW t **−1.64**; prediction > 0, gate +2.0): no rebound. Day 0 −5.12% (t −2.47).
  Intraday from T+1h to the day-0 UTC close **−4.21%** (median −3.91%, 80% negative, t −6.58): the drop keeps going within the day.
  CAR +1..+30 +5.12% (t 1.42). Hedged 5-day long +1.20% (median −2.54%, worst −15.5%). Coins: ANT BTS CTXC DASH DCR GTO IOTX KAVA KMD
  LTC MBL NKN VITE XMR ZEC. The Korean-flow reversal of H099b does not hold for negative shocks; the intraday continuation is
  post-hoc and goes to H108b.

## H108b — Post-hoc: after an Upbit warning designation the coin keeps falling until the UTC close (registered 2026-12-03 after H108 discovery; validation-only at the stricter gate)

* **Origin:** H108 discovery secondary (T+1h → day-0 UTC close −4.21%, t −6.58, n 15 on 9 days).
* **Design (E121, unchanged events):** intraday drift = (coin − BTC) Binance hourly log change from the close of the hour after the
  notice (T+1h) to 24:00 UTC of day 0; notices after 21:00 UTC excluded. **Validation** (day 0 2023-01..2024-11): mean < 0 and NW t
  (5, event-day means) ≤ −2.0, ≥ 6 events (fewer = inconclusive). **Holdout** (2025-01..2026-09): single run, t ≤ −1.65.
* **Economics (reported):** short at the close of T+1h, cover at 24:00 UTC, BTC-hedged, 30 bp round trip, simple returns on spot
  prices as a proxy for the perp (funding over < 1 day ignored): mean, median, worst, hit.
* **H108b validation (E121, 2023-01..2024-11): INCONCLUSIVE — 3 events** (LINA, OMG, PLA; 10 skipped, not on Binance), below the
  registered minimum of 6. Intraday T+1h → close −1.64% (2 of 3 negative); intraday short +1.30%/trade. No t computed. Under the
  registered rules a holdout run requires a validation pass, so **the holdout is not read**; H108b moves to a prospective test (P018).

## H109 — Binance-specific demand: coins trading above their multi-venue index on Binance spot underperform next week (registered 2026-12-03, before downloading index prices)

* **Mechanism:** the cross-venue demand-shock idea behind H102 (withdrawn: no Upbit data path), now measurable from Binance's own
  archive. Each USDⓈ-M perp has an index price: a weighted composite of the coin's spot price on several exchanges. When Binance spot
  trades above that composite, Binance's own (retail-heavy) order flow is bidding the coin up harder than the rest of the market; if
  that is temporary local demand (as with the Upbit listing spike, H099b), the coin lags next week. **Competing prediction:** Binance
  leads price discovery, so a Binance premium is informed and the coin rises (a positive slope is recorded as REJECTED, wrong sign).
  Caveat: Binance spot is itself a component of the index, which compresses the measured premium.
* **Data (new):** `indexPriceKlines` 1d for every perp mapped to a top-200 spot coin (data.binance.vision, checksum-verified), 2020-01
  onward; Binance spot daily closes (`xs_panel`).
* **Signal:** BP_i(D) = ln(spot close / index close) at 00:00 UTC (both daily closes stamped at the same instant). Abnormal premium
  ABP = BP − its own median over days D−30..D−1 (≥ 20 obs). |BP| > 10% dropped (broken data).
* **Design (E122):** weekly at Monday 00:00 UTC t: ABP at t; return = Binance spot log return (t, t+7d] minus the sample mean.
  Universe: top-200 (`xs_panel`) with a perp index; weeks with ≥ 20 coins. **Primary:** Fama–MacBeth slope on the demeaned ABP rank,
  NW(4) t: slope < 0 and t ≤ −2.0 in discovery (weeks 2020-07..2022-12) → validation 2023–24 (t ≤ −1.65) → holdout single run.
* **Secondary:** raw BP rank; next-day horizon; by year; top-minus-bottom quintile in simple returns with 20 bp per unit turnover.
* **H109 data:** `indexPriceKlines` 1d for 461 perps (17,901 monthly files, 1,289 months absent from the archive; checksum-verified;
  `scripts/fetch_index_klines.py` → `um_index_1d.parquet` split by partition).
* **H109 discovery (E122, 128 weeks 2020-07..2022-12, median 113 coins/week): REJECTED.** FM slope on ABP rank **+14.3 bp/week**
  (NW t **+0.34**; prediction < 0, gate −2.0). The premium is tiny (median |BP| 2.7 bp) because Binance spot is a large index
  component. Raw BP +17.3 bp (t 0.44). By year 2020 +0.9, 2021 −26.3, 2022 +63.4 bp. Secondary, opposite to the registered sign:
  next-day slope **+58.4 bp (t +2.50)** — coins at a Binance premium rise the next day (Binance leads the other venues; no local
  overreaction). Low-minus-high quintile book −0.82%/week (t −1.69). No validation run; the next-day lead is not pursued
  (sub-day, a few bp of premium, and the same lead-lag family as H080, which costs exceed).

## H110 — Causal EMD trend (Huang et al. 1998) vs a simple multi-horizon trend (registered 2026-12-03, before any computation; owner asked about EMD)

* **Question:** Empirical Mode Decomposition separates a price series into oscillating modes (IMFs) and a slow residual. Published
  EMD forecasting results often decompose the full series before splitting train/test, so each "predictor" at time t contains
  information from after t (the spline envelopes need extrema on both sides). Does a **causal** EMD trend signal — decomposition of
  trailing data only, read at its last point — beat the simple H017 trend filter? And how much does the non-causal version flatter?
* **Framework (E123 = E031 / H017):** top-50 universe (BTC excluded by the panel), monthly rebalance on day 1 at 00:00, executed at
  the next day's price, vol-scaled long/flat w = signal × (0.40/σ)/N, 15 bp per side. Eligible: in the universe with a complete
  512-day price history (no gaps) at the rebalance date; both strategies use the identical eligible set.
* **EMD signal (fixed):** PyEMD 1.9.0 `EMD()` with default settings on the trailing 512 daily log closes ending at the rebalance date.
  Slow component = residue + every IMF whose mean period (2 × 512 / number of zero crossings) is ≥ 120 days. Signal = 1 if the
  slow component's value at the last point exceeds its value 30 days earlier, else 0. **H017 signal:** max(mean sign of the 30/90/
  180/365-day log returns, 0).
* **Primary:** monthly return difference EMD book − H017 book (same coins, same scaling): mean > 0 and HAC(3) t ≥ 2.0 in discovery
  (2019–22) → validation 2023–24 (t ≥ 1.65) → holdout single run. **Secondary:** each book's Sharpe, max drawdown and α vs
  always-long; BTC-only versions (EMD vs 200-day MA, descriptive).
* **Leakage demonstration (descriptive, not a hypothesis):** the same EMD rule applied to a single decomposition of each coin's
  *whole* log-price series through the end of the partition (non-causal), read at each rebalance date. Reported side by side.
* **H110 discovery (E123, 48 monthly rebalances 2019–22, median 26.5 eligible coins with 512 days of history): REJECTED.** Causal EMD
  book: Sharpe 0.35, max DD −31%, α vs always-long −1.0%/yr (t −0.23); H017 book on the same coins: Sharpe 0.77, max DD −12%, α
  +7.2%/yr (t 1.33). **Primary EMD − H017 −0.43%/month (HAC t −1.20).** EMD is long more often (55% vs 33% of coin-months; sign
  agreement 66%). **Leakage demonstration:** the non-causal EMD book (one decomposition through 2022-12-31) shows Sharpe **1.24**, max
  DD −12%, α **+21.0%/yr (t 4.17)**; non-causal minus causal **+1.96%/month (t +3.83)** — entirely look-ahead. BTC alone (monthly,
  long/flat, descriptive): causal EMD Sharpe 0.73 (DD −56%), 200-day MA 0.73 (DD −59%), buy-and-hold 0.83 (DD −73%). No validation run.

## H111 — After Binance announces a spot delisting, the coin keeps falling until it is removed (registered 2026-12-03, after reading announcement titles only, before collecting timestamps or computing any return)

* **Mechanism:** a delisting announcement removes the deepest market for the coin a week or two ahead. Holders who must or want to
  exit (index trackers, funds, retail who cannot move coins elsewhere) sell over the remaining days, and other venues often follow,
  so the announcement drop under-reacts and the price keeps sliding (H108: Upbit warnings also kept falling). **Competing
  prediction:** the announcement-hour crash overshoots and partly reverses; a significant positive CAR is recorded as REJECTED
  (wrong sign).
* **Data (new):** Binance announcements CMS API (browser): catalog 161 (delistings, 2022-02 onward) and catalog 49 (news, older);
  titles "Binance Will Delist <coins> on <date>" for spot delistings, excluding futures, margin, P2P, staking, stablecoin-region and
  single-pair removals. Announcement time T = the article's publish time (detail API). Binance USDT spot hourly closes.
* **Events:** each listed coin with a Binance USDT spot series covering ≥ 60 days before T and the full outcome window; day 0 = UTC
  date of T; delisting date ≥ day 0 + 6 (else excluded). One announcement = one event day (coins averaged within it).
* **Primary (E124):** CAR = Σ (coin − BTC) Binance daily log returns, close of day 0 → close of day 5. Mean < 0 and NW t (5 lags,
  announcement-day means) ≤ −2.0 in discovery (T ≤ 2022-11-30, ≥ 10 events) → validation 2023-01..2024-11 (t ≤ −1.65, ≥ 10 events)
  → holdout 2025-01..2026-09 single run. Fewer events = inconclusive → prospective, holdout not read.
* **Secondary:** announcement move (close of T−1h → close of T+1h); intraday T+1h → day-0 UTC close; days +1..+(last full day
  before removal). **Economics:** BTC-hedged perp short from the close of day 0 to day 5 where a perp is still trading, 30 bp plus
  funding (reported with n; many delisted coins have no perp).
* **H111 data:** 48 spot-delisting announcements 2018-10..2026-10 from both catalogs (`data/raw/binance/binance_spot_delist_announcements.txt`,
  hash 330668516 verified); 3 early titles lack the "on <date>" pattern and are excluded by the rule.
* **H111 discovery (E124): INCONCLUSIVE — 4 events on 1 announcement** (BTG, DNT, NBS, TCT, 2022-10-13); 35 coins announced in
  2021–22 had no Binance USDT spot series (BTC-quoted only). Descriptive: announcement hour −19.6%, day 0 −24.9%, days +1..+5 −14.3%.

## H111v — Validation-only version of H111 (registered 2026-12-03 after H111's discovery was inconclusive for lack of events; 2023–24 returns not yet computed; precedent H085v/H086v)

* Identical events, code and statistic (E124). **Validation** (announcements 2023-01..2024-11): mean CAR(+1..+5) < 0 and NW t (5,
  announcement-day means) **≤ −2.0** (stricter than −1.65), ≥ 10 events (fewer = inconclusive → prospective, holdout not read).
  **Holdout** (2025-01..2026-09): single run, t ≤ −1.65, ≥ 10 events.
* **H111v validation (E124, 36 coins on 12 announcements 2023-01..2024-11; 8 without USDT spot): PASS.** Days +1..+5 vs BTC **−12.41%**,
  median −13.60%, 75% negative, NW t **−3.13** (gate −2.0). Announcement hour −38.1% (t −11.2); day 0 −41.2%; T+1h → day-0 close −3.1%
  (t −0.99); day-0 close → last hour before removal −59.5% (median −43.5%, t −6.5). Perp short 5 days (12 with a perp still trading):
  +2.92%/trade, median +6.96%, worst −45.6%, hit 66.7%. Holdout (announcements 2025-01..2026-09) runs once after this commit.
* **H111v holdout (E124, single run 2026-12-03, access logged — the log line reads "H111 final holdout test" because the label was
  not updated; it is this H111v run; 81 coins on 16 announcements 2025-01..2026-09): PASS → REPLICATED.** Days +1..+5 vs BTC **−24.12%**,
  median −22.07%, 81.5% negative, NW t **−4.26** (gate −1.65). Announcement hour −24.1% (t −7.0); day 0 −29.3%; T+1h → day-0 close
  −3.9% (t −1.85); day-0 close → last hour before removal **−72.3%** (median −71.8%, t −8.9). Perp short 5 days (54): mean **+1.63%**,
  median +14.57%, hit 77.8%, worst **−328.5%** — the squeeze tail (shrinking float) erases the typical win. Reading: a delisting
  announcement is under-reacted to in every period; the usable result is for holders (exit at once), not a short book.
  Forward test P019.

## H112 — Binance's "Monitoring Tag" (delisting-risk warning) is under-reacted to: tagged coins keep falling (registered 2026-12-03, after reading titles only; validation-only, no discovery period exists)

* **Mechanism:** H111v showed delisting notices are under-reacted to. The monitoring tag (introduced 2023-08) flags coins at risk of
  delisting a step earlier; if holders under-react to that warning as well, tagged coins keep lagging after the notice.
  **Competing prediction:** the tag is weak or already-priced news and the notice-day drop reverses (a positive CAR = REJECTED,
  wrong sign).
* **Data (new):** Binance CMS news catalog (browser): notices titled "Binance Will Extend the Monitoring Tag to Include <coins> …"
  (28 titles 2023-10..2026-11; the 2023-08 introduction article and pure removal notices are not events). Coins parsed from the
  "Include …" list only (not from "Remove …" clauses). T = publish time.
* **Events:** coin with Binance USDT spot ≥ 60 days before T; **excluded** if a Binance spot-delisting announcement for the coin
  (H111 file) falls in [day 0, day 5].
* **Design (E125 = E124 logic):** CAR = Σ (coin − BTC) daily log returns, close of day 0 → close of day 5. No discovery period (the
  tag did not exist before 2023), so, as with H085v/H086v/H111v: **validation** (notices 2023-08..2024-11) mean < 0 and NW t (5,
  notice-day means) **≤ −2.0**, ≥ 10 coins on ≥ 4 notices (fewer = inconclusive → prospective, holdout not read) → **holdout**
  (2025-01..2026-09) single run, t ≤ −1.65.
* **Secondary:** notice hour (close T−1h → close T+1h); day 0; CAR +1..+30; share later delisted (descriptive). **Economics:** 5-day
  BTC-hedged perp short where a perp trades, 30 bp plus funding (mean, median, worst).
* **H112 data:** 26 inclusion notices 2023-10..2026-11 (`data/raw/binance/binance_monitoring_tag_notices.txt`, hash 3084054292 verified).
* **H112 validation (E125, 34 coins on 5 notices 2023-10..2024-10): INCONCLUSIVE.** The registered statistic (NW t, 5 lags, over
  notice-day means) cannot be computed from 5 notices (the code requires > 5), so there is no pass; the statistic is not replaced
  after the fact. Descriptive: days +1..+5 vs BTC −12.22% (median −12.08%, 91% negative); all five notice means negative (−10.2,
  −18.2, −6.2, −12.1, −9.2%); notice hour −7.6%; day 0 −13.1%; day-0 close → day 30 −14.7%; 85% of the coins were later delisted.
  Perp short 5 days (13): +6.88%/trade, median +4.71%, worst −7.6%. **Holdout not read; → prospective P020.**

## H113 — Re-imposed short-sale constraint: when Binance delists a coin's USDT perp but keeps spot trading, the coin rises (registered 2026-12-03, after reading notice titles only, before collecting coins/times or computing any return)

* **Mechanism (Miller 1977; the lab's M1/M1' barrier):** H010/H011 found coins fall once they become shortable. Removing the only
  liquid way to short a coin should do the reverse: shorts must cover before the contract is removed and pessimists lose their
  outlet, so the spot price rises relative to BTC. **Competing prediction:** a perp delisting signals a weak coin (low interest,
  often followed by spot delisting) and the price falls (a significant negative CAR = REJECTED, wrong sign).
* **Data (new):** Binance CMS announcements (browser): notices titled "Binance Futures Will Delist …" (74 titles 2021–2026).
  **Events:** coins whose **USDT-margined** perp is delisted (titles/bodies; BUSD-, USDC- and COIN-margined contract delistings are
  not events, since a USDT perp remains); the coin must keep a Binance USDT spot market through day 5 and have ≥ 60 days of spot
  history; **excluded** if a Binance spot-delisting notice for the coin (H111 file) falls within ±30 days, or another USDT perp for
  the same coin keeps trading. T = publish time; day 0 = UTC date of T.
* **Primary (E126):** CAR = Σ (coin − BTC) Binance spot daily log returns, close of day 0 → close of day 5. Statistic: mean over
  notices of the notice-mean CAR, **t = mean / (s.d./√n_notices)**; requires **≥ 8 notices** (fewer = inconclusive → prospective,
  holdout not read). Discovery (T ≤ 2022-12-31): mean > 0 and t ≥ 2.0 → validation 2023-01..2024-11: t ≥ 1.65 (≥ 8 notices) →
  holdout single run.
* **Secondary:** notice-hour move; CAR from day-0 close to the last spot close before the perp's removal time; CAR +1..+30
  (does any overpricing reverse after removal?).
* **H113 data:** 74 futures-delisting notices 2021–2026 (`data/raw/binance/binance_futures_delist_notices.txt`, hash 613079788
  verified); 2023's many notices concern BUSD-quoted perps only (a USDT perp remained) and are not events.
* **H113 discovery (E126, 13 coins on 9 notices 2022; DOTECO, FTTBUSD and LUNA without a usable spot series): REJECTED.** Days
  +1..+5 vs BTC, notice-level mean **−5.50%** (coin mean −7.16%, 15% positive), t **−1.42**: no rise (prediction > 0, gate +2.0).
  Notice hour +14.4% (t 1.0; 54% positive) — some covering squeezes at the notice — and day 0 +5.4% (t 1.1), then the drift turns
  down; day-0 close → removal +6.9% (t 0.54, 6 notices); +1..+30 +5.5% (t 0.6). A perp delisting reads as a weak-coin signal, not
  a binding short constraint (most of these coins could still be borrowed on margin or shorted elsewhere). No validation run
  (2023–24 has only ~5 USDT-perp notices anyway).

## H114 — Launchpool listings fade more than other new listings (registered 2026-12-03, after reading Launchpool titles only; uses H030's events, holdout spent)

* **Mechanism (supply overhang, H030/H042):** Launchpool tokens are farmed for free by users who lock BNB for a few weeks; most farmers
  are not holders and sell after the listing, on top of the usual new-listing fade. Prediction: H030's 60-day fade (CAR days 2..62
  vs the top-200 market) is deeper for Launchpool listings.
* **Data (new):** Binance CMS "New Cryptocurrency Listing" catalog (2,312 titles, browser): titles "Introducing <name> (<TICKER>) on
  Binance Launchpool…" (64; titles without a ticker in parentheses, e.g. batched fan tokens, are not events). Events and CARs:
  H030's E044 event files unchanged.
* **Statistic:** within a partition, mean CAR(2..62) of Launchpool listings minus mean CAR of the other listings, Welch t.
  Discovery: listings with day 0 from 2020-09-01 (Launchpool began 2020-09) to the end of the E044 discovery file; validation:
  E044 validation file. Gates: difference < 0 and t ≤ −2.0 (discovery), t ≤ −1.65 (validation), ≥ 8 Launchpool events each
  (fewer = inconclusive). **Holdout:** H030's holdout is spent, so a validation pass leads to a prospective registration.
* **Secondary:** CAR 2..32 and 32..92 split; perp-short net (E044 `short_net`) by group.
* **H114 data:** 62 Launchpool tickers from 64 titles (`data/raw/binance/binance_launchpool_tickers.txt`, hash 1911619915 verified).
* **H114 discovery (E127, listings 2020-09..2022-10: 20 Launchpool vs 185 other): REJECTED.** CAR(2..62) Launchpool −36.49% vs other
  −30.81%: difference **−5.68 pts, Welch t −0.56** (gate −2.0); medians −43.8% vs −32.7%. Days 2..32 +6.4 pts (t 0.59); days 32..92
  −9.0 pts (t −0.83). The perp-short comparison is not meaningful (only 2 Launchpool listings had a perp at entry). Every new listing
  fades about a third in two months; free farmed supply does not measurably add to it. No validation run.

## H115 — Tokens of hacked DeFi protocols keep falling after the hack (registered 2026-12-03, after reading the hacks schema only, before mapping events or computing any return)

* **Mechanism:** a protocol exploit is public within hours, but its consequences — lost deposits, TVL withdrawals, governance fights
  over compensation, possible token dilution to refill reserves — unfold over weeks. If investors under-react (as with Binance's
  delisting notices, H111v), the token keeps lagging after the first days. **Competing prediction:** panic selling overshoots and the
  token rebounds (a significant positive CAR = REJECTED, wrong sign).
* **Data (new):** DefiLlama hacks endpoint (`api.llama.fi/hacks`, public; 1,388 records with date, amount, protocol id), mapped to a
  token through DefiLlama's protocol list (`api.llama.fi/protocols`: id → symbol, including parent protocols); Binance USDT spot.
* **Events:** amount ≥ $1M; protocol symbol trades on Binance USDT spot with ≥ 60 days of history before day 0; stablecoins and
  wrapped assets excluded; same token hacked again within 30 days: first event only. Day 0 = the hack's UTC date.
* **Primary (E128):** CAR = Σ (coin − BTC) Binance daily log returns from the close of day 1 to the close of day 30 (days +2..+30; day
  1 left for the news to spread). Mean < 0 and NW t (5 lags, event-day means) ≤ −2.0 in discovery (day 0 ≤ 2022-11-30, ≥ 10 events)
  → validation 2023-01..2024-11 (t ≤ −1.65, ≥ 10 events) → holdout 2025-01..2026-09 single run. Fewer events = inconclusive →
  prospective, holdout not read.
* **Secondary:** day 0 and day 1 moves; days +2..+5; by size (amount above/below the median); perp short +2..+30 (BTC-hedged, funding,
  30 bp; mean, median, worst).
* **H115 data:** 1,388 hacks; 434 map to a DefiLlama protocol symbol; 72 events ≥ $1M on Binance USDT tokens
  (`data/raw/defillama/hacks/hack_events.csv`; raw JSON checksums in `other.jsonl`).
* **H115 discovery (E128): INCONCLUSIVE — 8 events** (14 hacked tokens lacked 60 days of Binance USDT history). Descriptive: days
  +2..+30 −3.06% (t −1.06); day 0 −6.6%, day 1 −4.0%, days +2..+5 −11.68% (7 of 8 negative). Events: BNB 2019 +15%, YFI 2021 −5%, RUNE
  2021 +11%, COMP 2021 −32%, MIR 2021 −9%, BADGER 2021 −4%, MIR 2022 +22%, PNT 2022 −22% (days +2..+30).

## H115v — Validation-only version of H115 (registered 2026-12-03 after H115's discovery was inconclusive for lack of events; 2023–24 returns not yet computed; precedent H111v)

* Identical events, code and **primary window (days +2..+30)** — the short window that looked strong in the 8 discovery events is
  not promoted to primary. **Validation** (2023-01..2024-11): mean < 0 and NW t (5, event-day means) **≤ −2.0**, ≥ 10 events (fewer =
  inconclusive → prospective, holdout not read). **Holdout** (2025-01..2026-09): single run, t ≤ −1.65, ≥ 10 events.
* **H115v validation (E128, 16 events 2023-01..2024-11): FAIL.** Days +2..+30 vs BTC **−7.53%**, median −16.24%, 62.5% negative, NW t
  **−1.67** (gate −2.0). Note: the script initially printed "pass" because it still applied H115's −1.65 validation gate; corrected to
  H115v's registered −2.0 (E128 `GATE`) and re-run: fail. Day 0 −5.4% (t −4.3); days +2..+5 −2.5% (t −2.6). Descriptive, after the
  test: hacks at or above the median amount −22.21% (8 events, 7 negative, t −10.3), below the median +7.15% (t 1.5). Perp short
  (12) mean +1.1%, median +14.8%, worst −140.7%. **Holdout not read.** The size split is post-hoc → prospective P021 only.

## H116 — The crowded side loses after Binance shortens a perp's funding interval (registered 2026-12-04, before any return is computed; validation-only, no discovery period exists)

* **Mechanism:** Binance switches a perp from 8-hourly to 4- or 1-hourly funding when its funding rate hits the cap, i.e. when one
  side is so crowded that the capped rate no longer clears the imbalance. The switch marks extreme, one-sided leveraged positioning;
  if crowded positions are wrong on average (H004/H016 logic), the coin moves against the paying side over the next days.
  **Competing prediction:** the crowded side is informed or momentum continues (a negative crowd-loss = REJECTED, wrong sign).
* **Data:** Binance USDⓈ-M funding settlements (`funding_interval_hours`, from settlement spacing in the archive) and USDⓈ-M 1h klines.
  Switches before 2023 are too rare (4), so 2023–24 is the first test.
* **Events:** the first settlement of a USDT perp with interval < 8 h after ≥ 30 days at 8 h; one event per perp per 90 days; perp
  listed ≥ 60 days. Sign s = sign of the summed funding over the 24 h before the switch (+1 longs paying). Time t = that settlement.
* **Primary (E129):** crowd-loss = −s × [(coin perp − BTCUSDT perp) log return from the close of t+1h to the close of t+73h].
  **Validation** (events 2023-01..2024-11): mean > 0 and NW t (5 lags, event-day means) **≥ 2.0**, ≥ 20 events (fewer =
  inconclusive → prospective, holdout not read) → **holdout** (2025-01..2026-09) single run, t ≥ 1.65.
* **Secondary:** split by s (long-crowded vs short-crowded); 24-h horizon; funding paid/received by the contrarian position over the
  72 h; contrarian perp trade net of 30 bp and funding (mean, median, worst).
* **H116 validation (E129, 2023-01..2024-11): INCONCLUSIVE — 16 events on 9 days** (< 20 registered; most perps that use short
  intervals were listed with them, so they never "switch" after 30 days at 8 h). Holdout not read. Descriptive, **opposite to the
  prediction:** crowd-loss 72 h −10.40% (median −6.32%, 31% positive, t −2.28); 24 h −8.42% (t −4.99). 10 of 16 events were
  short-crowded (negative funding): those coins kept rising (−12.76% crowd-loss, 80% of cases); the contrarian perp trade lost
  −6.12% (median −5.16%, worst −33.1%). If anything, capped-funding squeezes continue for a few days rather than reverse. Not
  registered as a prospective (post-hoc reversal of the registered sign, small sample).

## H117 — Coins with Korean retail access (an Upbit KRW market) underperform the rest of the top 200 (registered 2026-12-04, before any computation)

* **Mechanism:** H099b showed Upbit listings inject a Korean retail demand spike that reverses. If Korean retail access keeps coins
  persistently bid (a segmented, speculative clientele like the lottery effect), Upbit-listed coins should earn lower subsequent
  returns than comparable coins without that access. **Bias, stated in advance:** the Upbit dates (H099 file) cover only markets
  listed on 2026-12-03; coins Upbit delisted (typically poor performers) are counted as "no Upbit market", which biases the test
  *towards* Upbit coins doing better, i.e. against the hypothesis.
* **Design (E130):** month start d; universe = `xs_panel` top-200 (BTC excluded). K = 1 if the coin's Upbit KRW first day (or
  "pre2018") is ≤ d − 30 days, else 0. Return = next-month log return minus the universe mean (as E101). **Primary:** monthly
  cross-sectional slope on demeaned K (= Upbit-minus-other mean return), months with ≥ 15 coins in each group, NW(3) t: slope < 0
  and t ≤ −2.0 in discovery (2019-01..2022-12) → validation 2023–24 (t ≤ −1.65) → holdout single run.
* **Secondary:** joint FM with log age, IVOL and 1-month return (rank-demeaned); simple-return long-other / short-Upbit book, 15 bp
  per unit turnover; by year.
* **H117 discovery (E130, 43 months 2019–22 with ≥ 15 coins per group; median 39 Upbit vs 137 other coins): REJECTED.** Upbit minus
  other **+1.76%/month** (NW t **+1.54**; prediction < 0, gate −2.0), positive every year (2019 +0.3, 2020 +2.1, 2021 +2.4, 2022 +1.5).
  Joint with log age, IVOL and 1-month return: K **−0.83% (t −0.38)** — Upbit lists older, less volatile coins, which outperform
  anyway (age t +2.78, IVOL t −4.49), and the survivorship bias stated in advance flatters Upbit coins further. Book long-other /
  short-Upbit −0.68%/month (t −0.44). No validation run.
