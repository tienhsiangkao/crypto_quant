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
