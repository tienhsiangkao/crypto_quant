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
