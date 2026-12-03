# Knowledge Base — Findings

Each entry: prior belief → question → evidence → explanation → alternatives → replication →
costs → when it fails → confidence → next. Evidence classes per CLAUDE.md. Numbers trace to
experiment IDs (`research/experiments/E0xx_*`) and figures (`figures/E0xx_*`).

---

## F001 — Atlas of BTC/ETH/ETHBTC return structure (E001, E002) — DESCRIPTIVE, discovery 2017-08..2022-12

* **Tails:** Hill tail index α ≈ 2.7–2.9 at 1–15 min, 3.1 at 1h, 3.3–3.7 at 1d (1% tail). Excess
  kurtosis 96–129 at 1m, 11–14 at 1d. |z| > 4 occurs ~0.8–0.9% of the time at 1m–4h (Gaussian:
  0.006%). Variance is finite but fourth moments are not reliably so → kurtosis-based inference
  is unstable; use tail-robust statistics.
* **Scaling:** std(h) ∝ h^H with H = 0.47 (BTC), 0.48 (ETH), 0.49 (ETHBTC) over 1m–1w →
  near-diffusive; slight sub-diffusion from short-horizon reversal.
* **Volatility clustering / long memory:** ACF(|r_5m|) ≈ 0.40 at lag 1, still ≈ 0.1 at 20 days,
  approximately power-law decay (`figures/E001_acf.png`).
* **Linear dependence is mostly an artifact of pooling:** raw 1m ACF(1) = −0.06 (BTC), −0.08
  (ETH), −0.13 (ETHBTC) but it is −0.19/−0.27/−0.29 in 2017 and ~0 to +0.02 in 2021–22.
  Pooled, unstandardized ACFs are variance-weighted toward turbulent, illiquid early periods
  (bid–ask bounce). **Method rule adopted:** dependence is measured on vol-standardized returns
  and tested against a sign-flip null that preserves the volatility path.
* **Lead–lag:** corr(BTC_{t−1m}, ETH_t) fell from 0.085 (2018) to 0.018 (2022) and became
  symmetric with ETH→BTC — information diffusion between the two majors at 1-minute scale has
  essentially closed on Binance spot.
* **Seasonality:** no day-of-week mean effect survives 7-way multiplicity (largest: Thursday
  BTC −42 bp, se 29). Strong intraday volume/volatility seasonality (US hours).

## F002 — The 24-hour echo (H001) — REPLICATED in validation, FAILED in holdout

* **Prior:** no reason to expect a specific 24h lag.
* **Evidence:** corr(u_t, u_{t−24}) ≈ −0.031 (BTC), −0.033 (ETH) in 2018–22, negative every
  year, z = 5.3 vs sign-flip null; onset exactly at lag 288 (5-min bars) and decaying over ~25 min;
  driven by large lagged moves; ~0 in ETHBTC. Validation 2023–24: −0.027 / −0.022 (p = 0.02).
  **Holdout 2025-01..2026-10: +0.008 / −0.003 (p = 0.70).**
* **Explanation (conjectured):** rolling-24h-window "drop-out" flows (USD-quoted 24h-change
  displays and 24h-lookback bots), consistent with sharp onset and USD-pair specificity.
* **Alternatives:** a daily periodic hedging/rebalancing flow that changed after 2024 (spot ETF
  era changed the intraday flow mix); simple decay through arbitrage.
* **Economics:** ~7–10 bp expected reversal after |u| > 2 moves — below a taker round trip.
* **Status / confidence:** a real historical regularity (2018–2024) that is not present in
  2025–26. Cannot distinguish "arbitraged away" from "flow population changed". Not usable.
* **Next:** test on perps and other venues (if the drop-out flow migrated rather than
  disappeared, it may appear at other lags or venues); examine whether onset sharpness persisted.

## F003 — Multi-scale time-series momentum (H002, H002-S1) — statistical INCONCLUSIVE in holdout; strategy FALSIFIED

* **Evidence:** standardized slope of 24h-forward return on multi-lookback (12h–1w) trend
  signal: 0.105 discovery, 0.071 validation, 0.054 holdout (p = 0.075; positive in all 3 pairs).
  The effect is weakening monotonically but remains positive.
* **Strategy (perps, vol-targeted, 1h delay, base costs):** net SR 1.07 (2020–22), 1.09
  (2023–24), **−0.22 (2025–26)**. Gross SR in holdout was still positive (0.18 / 0.53); costs at
  113–242× annual turnover consumed it.
* **Decomposition (E007):** the long leg carried everything (net SR ≈ 1.2–1.3, 2020–24); the
  short leg was ≈ 0 or negative. Survives execution delays up to 6h (not microstructure). Short
  lookbacks (12–24h) do not pay for their turnover; 72h–2w lookbacks do the work.
* **Interpretation:** what looked like symmetric trend-following was largely "be long during
  up-trends" in a period with strong up-trends. Up-moves persist; down-moves do not continue
  reliably (consistent with crash–rebound dynamics and short squeezes). In range-bound 2025–26
  the gross edge shrank below costs.
* **Confidence:** moderate that weak TSMOM exists in crypto at multi-day horizons; low that it is
  tradable at hourly rebalancing with taker costs.
* **Next:** prospectively score (P002). Investigate lower-turnover, long-biased formulations
  only as *new* hypotheses confirmed prospectively (holdout spent for this family).

## F004 — Volatility-regime sign switch at 1–4h horizons (H003) — REPLICATED (validation + holdout)

* **Prior (literature):** short-horizon reversal is compensation for liquidity provision and
  should strengthen when volatility is high (Nagel 2012; Campbell–Grossman–Wang 1993).
* **Evidence:** D = slope(low vol) − slope(high vol) for 1–4h lookbacks/horizons:
  0.048 (2018–22, z 4.8, positive every year), 0.033 (2023–24, p 0.027), **0.033 (2025–26,
  p 0.030, positive in all three pairs).** In calm regimes 1–4h moves continue (slopes ≈ +0.03
  to +0.07); in turbulent regimes they partially revert (≈ −0.01 to −0.03) (`figures/E004_surface.png`).
* **Mechanism (supported, not proven):** see `research/mathematical_notes/MN001_regime_sign_switch.md`.
  Two-component model: persistent information flow + transient liquidity shocks whose variance
  share rises with volatility. Predicts a *continuous* decline of the slope in vol, which is
  testable and not yet tested.
* **Alternatives:** liquidation cascades (forced deleveraging overshoot) concentrated in
  high-vol periods — would predict asymmetry (reversal mainly after down-moves); conditioning
  artifact of the vol estimator (both z and y scaled by σ_t — sign-flip null controls for this).
* **Mechanism evidence (E010, discovery, exploratory):** (i) slope declines across vol deciles
  (Spearman −0.56 to −0.81), with the largest effect being *continuation in the calmest decile*
  (4h slope 0.23 BTC / 0.16 ETH); (ii) high-vol reversal is **asymmetric**: E[u_{t+1} | u_t < −1]
  = +0.09 (BTC), +0.03 (ETH), +0.06 (ETHBTC) vs ≈ 0 after up-moves. This favours forced-selling /
  liquidation overshoot over the symmetric two-component model for the high-vol leg; the calm-leg
  continuation is symmetric. See `figures/E010_slope_by_vol_decile.png`.
* **Estimator robustness (E013, discovery):** pooled D ∈ [0.034, 0.054] over 15 vol-estimator
  variants (EWMA halflife 12h–2w × regime window 30–180d); all 45 asset-level values positive.
  The registered spec (0.048) is mid-range.
* **Liquidation mechanism tested and rejected for BTC/ETH (E011/E011b, H005):** high-vol
  reversal after down-moves is *not* concentrated in hours with sharp open-interest drops
  (dOI_z < −2: −0.02σ/+0.03σ vs −0.05σ/−0.06σ otherwise), and aggressive taker flow beyond the
  move predicts more continuation, not overshoot. Whatever supplies the reversal, it is not
  visible as perp deleveraging. Remaining candidates: spot dip-buying / market-maker inventory
  absorption independent of derivatives positioning; volatility-estimator mean reversion
  interacting with the asymmetric vol response (leverage effect) — to be tested.
* **Economics:** not yet assessed. Effect sizes (|slope| 0.01–0.07 at 1–4h) are small relative
  to taker costs; most plausible use is as a conditioning input (e.g. avoid chasing in high vol,
  execution timing), not a standalone strategy.
* **Confidence:** the most robust finding of session 1 (three independent periods). Still
  modest in magnitude.

## F005 — Cross-sectional funding crowding (H004, H004-S1) — REJECTED

* **Evidence:** low-funding perps beat high-funding perps by 72 bp/3d (t 2.7) in 2020-02..2022-12,
  surviving a past-return control; by year it was strong in 2020–21, zero in 2022, and **zero in
  2023–24 (−2 bp, t −0.1)**. Strategy net SR 1.79 → −0.53.
* **What persists:** the funding carry itself (shorting high-funding names collects ~9–19%/yr
  gross). This is carry / squeeze-risk compensation, not price predictability, and at daily
  rebalancing it does not cover costs.
* **Interpretation:** the price effect looks like a feature of the 2020–21 retail-leverage
  boom (crowded alt-coin longs, frequent liquidations), consistent with a crowding mechanism
  that requires a crowd. Alternatively it was arbitraged away as funding-arb capital grew.
* **Methodological lesson:** permutation nulls that keep costs but destroy the signal test
  "better than random", not "profitable"; always report net P&L against zero as well.
* **Next:** low-turnover funding-carry as an explicitly *carry* product (risk premium study:
  tail risk, squeeze drawdowns, capacity); funding *changes* and open-interest shocks
  (metrics data not yet downloaded).

---

## Synthesis after session 1 (2026-11-29)

1. Unconditional linear predictability in BTC/ETH is small and has been decaying: 1-minute
   bounce, BTC→ETH lead–lag, 24h echo and cross-sectional funding reversal all weakened or
   disappeared over 2017 → 2026. This is consistent with markets that are becoming more
   efficient as arbitrage capital grows, and it is a warning that any effect estimated on
   2018–2021 data is biased upward relative to today.
2. The one effect that held up across three independent periods is *conditional*: the sign of
   short-horizon autocorrelation depends on the volatility state. Conditional structure may be
   more persistent than unconditional structure, because it comes from how the market works
   (who supplies liquidity, and when) rather than from a mispricing someone can simply trade away.
3. Statistical replication ≠ economic value. Two strategies (TSMOM, funding book) passed
   validation and failed later: their gross edges were real but thin relative to turnover
   costs, and dependent on regime (bull trends; leverage booms).

---

# Session 2 (2026-11-29, continued)

## F006 — Liquidation overshoot does not explain the H003 reversal (H005) — REJECTED
* BTC/ETH (E011/E011b) and 22 perps (E012): reversal after high-vol down-moves is *not* concentrated
  in hours with sharp OI declines (22-perp alts-only diff −0.05σ, p 0.24–0.33). Aggressive taker flow
  beyond the move predicts slightly more continuation (informed flow), not overshoot.
* H003 itself is robust to the vol estimator (E013: 15 variants, D ∈ [0.034, 0.054]) and replicates
  cross-sectionally in 22 perps (E012 T3: −0.031, CI [−0.058, −0.006]).

## F007 — "Short-squeeze fade" was two crash days (H006) — REJECTED
* Shorting high-vol up-moves with sharp OI drops: mean +40 bp net, median −0.1 bp, hit rate 50%;
  LUNA (2022-05-11) and FTX (2022-11-08) days produce > 100% of P&L; ex-those two days ≈ −11,500 bp.
* Lesson: report the median trade and the top-day share for every event strategy.

## F008 — BTC/ETH cash-and-carry: a real premium, compressing toward the risk-free rate (C001-S)
* Net 16.0% (2020–22) → 10.3% (2023–24) → 3.8% (2025-01..2026-10); weekly Sharpe 4–8, drawdowns
  < 2%. Excess over T-bills ≈ 15% → 5% → ≈ 0. Selecting high-funding alts adds cost and basis risk
  and was worse (9.9% vs 16.0% in discovery); a simple funding filter was also worse.
* Interpretation: the price of leverage paid by long-biased perp traders has been competed down by
  growth in delta-neutral basis capital. Still the cleanest risk premium found, but at ≈ risk-free.
* Unmodeled risks: exchange default, collateral on the short leg, stablecoin de-peg.

## F009 — Cross-sectional residual momentum: strong 2018–2021, gone 2023–24 (H007, H007-S)
* 80-cell surface all positive in discovery (no 1-week reversal unlike equities); composite slope
  212 bp/7d (t 3.3), robust to winsorizing, delay, coin exclusion. Beta-neutral perp book: SR 1.50.
* Validation: slope 24 bp (t 0.47), book SR 0.07. 2022 already ≈ 0 in discovery.

## F010 — Numerical incident: numexpr + numpy 2.4 silently miscomputes large pandas ops
* pandas routes arithmetic on ≥ 1M-element frames to numexpr (16 threads); in this environment that
  returned wrong values ~1 in a few hundred operations, varying by process (E014 basis leg −79% vs −1%).
* Fixed globally (`src/__init__.py`), guarded by `tests/test_numerics.py`. Audit: all 2,067 recorded
  values of E001/E005/E006/E008/E009 reproduce exactly (their arrays were below the threshold).
* New rule: results entering the registry must reproduce in two fresh processes.

## Synthesis after session 2 — the 2022 regime break

| Effect | 2018/20–2021 | 2022 | 2023–24 | 2025–26 |
|---|---|---|---|---|
| 24h echo ρ (H001) | −0.03 | −0.02 | −0.02 | +0.01 |
| TSMOM strategy SR (H002-S1) | 2.0 / 0.0 | 0.4–0.8 | 1.1 | −0.2 |
| Funding X-section book SR (H004-S1) | 2.8 / 2.5 | −0.2 | −0.5 | — |
| X-sectional momentum book SR (H007-S) | 2.8 / 1.6 | −0.2 | 0.07 | — |
| BTC/ETH carry excess over T-bills | ~13–32% | ~1% | ~5% | ~0% |
| Vol-regime sign switch D (H003) | 0.05 | 0.03 | 0.03 | 0.03 |

Every *unconditional* return predictor and every premium with a simple harvesting rule decayed
after the 2020–21 retail/leverage boom; the only stable regularity is *conditional* (H003) and is
small. Working theory (M1): crypto inefficiency on Binance majors was a capital-scarcity phenomenon
that closed as arbitrage capital arrived; if true, it should survive where capital is still thin —
tested next on the long tail (H008).

## F011 — Long-tail winner fade is a short-sale-constraint effect (H009, E020–E022)
* Tail (volume ranks 51–200) composite winners underperform the tail by −160 bp/7d (discovery,
  t −4.1) and −109 bp (validation, t −3.5). The registered H009 primary (linear slope) missed its t bar
  → INCONCLUSIVE by rule.
* **Decomposition (E022, discovery):** winners WITHOUT a perp −201 bp (t −4.6); winners WITH a
  perp −12 bp (t −0.13). Only 28.5% of winners are shortable.
* Executable BTC-hedged short book (H009-S): net SR −1.30, maxDD −99% (2021 alt season) → REJECTED
  at the discovery gate.
* Interpretation: Miller (1977) overpricing under short-sale constraints — the inefficiency exists
  exactly where it cannot be arbitraged. Strong mechanistic support for M1. Practical use: an
  avoidance filter for long tail exposure, not a short strategy.
* Implied testable event: perp listing removes the constraint → overpricing should correct at launch,
  more so after a run-up (E023, H010).

## F012 — Perp listings: short-constraint removal (H010, H010-S, E023)
* Coins that get a Binance perp after ≥ 60 days of spot trading run up into the listing (+44% / +37% /
  +17% market-adjusted over 30 days in discovery / validation / holdout; announcement window +15–18%,
  t 2.9–4.9 in every period) and then fall (post-30-day market-adjusted −10.4% / −6.8% / −6.5%).
* High-run-up events: −26.5% (t −3.4) discovery, −10.2% (t −1.39) validation → stat INCONCLUSIVE.
* Tradable BTC-hedged 30-day short of the new perp (net of 30 bp/side and actual funding): high run-up
  +19.4% (disc.), **+19.2% mean / +19.2% median / 72% hit (validation, PASS)**; holdout had 1 event.
  All-event version: +18.4% (val., t 4.4), +27% (holdout, 12 events). Worst single events −51% to −111%.
* Caveats: (1) BTC hedge leaves alt-vs-BTC beta, which paid in 2022–26 and would hurt in alt seasons;
  (2) per-event tail risk is extreme (needs small sizing and a stop); (3) **the event population is
  disappearing** as Binance lists perps at/before spot — the exploitable opportunity set is shrinking.
* Mechanistic picture with F011: overpricing accumulates where shorting is impossible and corrects
  when shorting becomes possible. This is the clearest "why" found so far for a crypto inefficiency.

## F013 — Placebo test confirms the short-sale-constraint mechanism (H011, E024)
* Adding Bybit listing dates (468 coins, scraped from public.bybit.com) separates *first-time
  shortability* (FIRST) from Binance listings of coins already shortable on Bybit (PLACEBO).
* Validation 2023–24: FIRST −5.7% over 30 days (t −2.07, n 85; high run-up −10.4%, t −1.58);
  PLACEBO +1.9% (t 0.37, n 29) **despite the same run-up (+31%) and announcement pop (+18%)**.
  Discovery agreed (FIRST −10.6%, t −2.08; PLACEBO +8.5%, n 6).
* This excludes "sell the news" and generic post-pump mean reversion: the decline happens when, and
  only when, shorting first becomes possible — Miller (1977) in crypto, cleanly identified.
* Economics: payoff is skewed — median 30-day short outcome +20% with 74–88% hit rates, but the mean
  is near zero to modest because of rare violent squeezes (−50% to −110%). A tradable version needs
  explicit tail control (stop-loss or capped-risk instruments), position sizing across many events,
  and multi-venue monitoring; the event rate on Binance alone is falling (~6/yr in 2025–26).

## F014 — The first-shortability decline cannot be harvested with simple stop rules (E025)
* 24 configurations of a squeeze-controlled short (stops, run-up filter, delayed entry) on 2020–22:
  none has a meaningful risk-adjusted edge (best mean R +0.07, t 1.24, from 24 tries). Stops trigger in
  31–71% of trades because prices often squeeze higher before the decline; without stops single events
  lose 150–260%.
* Interpretation (theory): this is limits to arbitrage in its textbook form — De Long, Shleifer,
  Summers & Waldmann (1990) noise-trader risk and Shleifer & Vishny (1997): the mispricing is real and
  its average correction is predictable, but the path risk borne by the arbitrageur (squeezes, margin
  calls) is large enough that capital-constrained shorts cannot extract it. The same forces that
  create the overpricing (crowded optimists, scarce shorts) generate the squeeze risk. This is also
  why the effect survives.
* What would be needed to harvest it: capped-loss instruments (puts — not listed for alts on major
  venues), a hedge against the squeeze factor (e.g. long other newly-listed/crowded coins), or very
  wide diversification across venues and events. None is available in the current data.

## F015 — A pumped-coin basket hedges squeezes only partially; discovery "success" was alt-season drift (H012-S, E026)
* Pair = short first-shortable coin + long equal-weight basket of the 20 most-pumped other coins.
* Discovery passed its gate (+42.5%/event, t 2.6) but the basket leg supplied +37% (2021 alone +53%):
  long exposure to the 2021 alt-season momentum factor, not hedging. Recorded before validation.
* Validation (as predicted) failed: +4.5%/event, t 0.59, worst −65%. With the drift gone, the basket
  does reduce variance (pair std 0.36 vs 0.52) — hourly correlation coin-vs-basket 0.47–0.62 — but
  idiosyncratic squeeze risk remains too large relative to the ~5–10% expected decline.
* Lesson: any "hedge" with its own expected return must be decomposed leg by leg before believing the
  combined result.

## F016 — H003's mechanism: three candidate explanations tested, none explains it (H005, H013, H015)
* Liquidation overshoot (H005, OI data): rejected on BTC/ETH and 22 perps.
* Minute-scale liquidity provision (H013, 1-minute impact decomposition, 2018–2024): the temporary share
  of aggressive-flow impact is ≈ 40% in both regimes and slightly *lower* on turbulent days
  (validation Δτ −0.022, t −1.74) → falsified. Turbulent-market flow is more informative, not less.
* Volatility feedback (H015): a small premium exists (validation b_v +0.043, t 2.25, both move signs),
  but H003's reversal term is unchanged when controlling for it.
* What remains: H003 operates at 1–4h horizons, is asymmetric (after down-moves), and is not visible
  in minute-level flow, OI, or the vol shock. Candidates: slower-moving discretionary dip-buying /
  rebalancing flows (e.g. funds rebalancing to target weights after drawdowns), or cross-venue
  arbitrage lags (Binance vs. other venues) during stress. Trade-size analysis (H014) is next.

## F017 — Thin liquidity alone does not preserve inefficiency; blocked shorting does (H016, M1')
* Funding crowding among perps ranked 41–150: +61 bp/3d (t 2.7) in 2020–22, +5 bp (t 0.4) in 2023–24;
  strategy SR 1.07 → −0.64. Same death as in the top-40 (H004).
* Combined with F011–F013: the surviving crypto inefficiencies sit behind *mechanical* arbitrage
  barriers (no shorting instrument), not merely low liquidity. Revised theory M1' in the registry.

## F018 — Trade-level data: minute-scale impact is carried by small aggTrades; aggTrade size is not order size (H014, E028)
* Pipeline: 168 months of Binance spot aggTrades (BTC, ETH 2018–2024, ~69 GB processed) → per-minute
  aggressor-signed flow by trade size; reconciles exactly with official klines (close, taker-buy, volume).
* Small-aggTrade flow (< $10k) has the largest immediate impact (~5–6 bp per std unit, ~42% persisting at
  30 min); mid ($10k–100k) is ~85–90% permanent; large (≥ $100k) flow moves prices on its own (b0 +1.7,
  ~77% permanent) but adds ≈ nothing once small flow is controlled.
* H014 (trade-size heterogeneity of τ) was ill-posed (ratio with near-zero denominator) → INCONCLUSIVE,
  validation unspent. Real fix: reconstruct taker orders from same-timestamp aggTrades (H014b).

## F019 — Long horizons: trend as crash insurance; 3–12m cross-sectional reversal came and went (H017–H019)
* **H017 (top-50 trend, monthly, vol-targeted):** long/flat SR 0.94 vs 0.74 always-long, maxDD −11% vs −47%
  (2019–22; 2022: −8% vs −43%). 2023–24 bull market: α −5.4%/yr but drawdown −15% vs −22% → INCONCLUSIVE.
  Trend behaves as crash insurance: it pays in bear markets and costs upside in bull markets; two years
  without a crash cannot measure the insurance value. Long/short trend added nothing reliable.
* **H018 (3–12m cross-sectional):** *reversal*, not momentum — winners underperform the next month:
  −5.7% (t −2.4) 2020–22, −5.5% (t −2.1) 2023–24, **+0.5% (t 0.15) in the 2025–26 holdout → falsified.**
  Economic spread inconsistent (≈0, +5%/mo, ≈0). Same arc as most effects: a multi-year regularity that
  did not survive into the latest period.
* **H019 (descriptive, ~2 cycles):** BTC/ETH forward 90–180d returns are higher above the 200d MA
  (BTC +28% vs +12% at 180d) and after 50–80% drawdowns (+20% at 180d); the equal-weight top-50 alt
  index stayed > 80% below its 2018 peak for most of 2018–2024 (persistent negative alt drift).
* Practical reading: long-horizon trend is the most plausible *risk-management* tool found (drawdown
  reduction in BTC, ETH and a diversified basket), not an alpha source; its evaluation needs a bear market.

## F020 — Dormant, not dead: two effects live only in a retail-leverage regime (H020, H021)
* Regime: median 7-day funding across 87 perps ≥ 15%/yr. ON ≈ 34% of days in 2020–22, 17% in 2023–24,
  **0% in 2025–26** (median 3.3%/yr).
* Cross-sectional residual momentum: ON +375/+455 bp per week (2020–22 / 2023–24, t 3.5 / 2.8) vs OFF
  +175 / −67. Tail-perp funding crowding: ON +210/+113 bp per 3 days (t 3.8 / 3.2) vs OFF ≈ 0 / −18.
  Top-40 funding crowding and hourly trend do not show this pattern.
* Gated books (descriptive, idea formed after validation): momentum SR 1.45 / 1.56, tail funding SR 1.63 /
  1.23, drawdowns 3–13%. Holdout untestable (no ON days) → prospective P005.
* Reinterpretation of the "2022 regime break": much of the apparent decay is regime absence. Effects
  driven by leveraged retail demand switch off when that demand disappears and may return with it.

## F021 — Large taker orders are the informed side (H014b) and avoidance of overpriced coins is too small to matter (H022)
* H014b (reconstructed taker orders, BTC+ETH): share of impact persisting 30 min — large 0.79 / 0.82 vs
  small 0.60 / 0.48 (2018–22 / 2023–24); gap t 1.65 → **7.5 (96% of months)**. Large orders also have
  ~3–4× lower impact per dollar. Small-order flow is about half transient (noise); large-order flow is
  informed. REPLICATED. Knowledge about price formation, not a standalone strategy.
* H022: excluding non-shortable recent tail winners from an equal-weight tail basket adds ≈ +1.2–1.3%/yr
  (t 0.3–0.8) — the excluded set is only 3–7% of holdings and the simple-return gap is much smaller than the
  log-return fade (right skew again). INCONCLUSIVE; not worth implementing on its own.
* Data lesson: token swaps/redenominations (COCOS, DREP) create +10,000% fake weekly returns across trading
  halts; always build multi-day returns from daily returns with full trading coverage.

## F022 — Break-even trading costs: fees rescue little; the regime matters more (E036)
* Per-side break-even cost / cost for net SR 0.5, 2023–24: top-40 funding book 8.6 / 2.6 bp; small-perp
  funding book 10 / 6 bp; X-sectional momentum 16 / 3 bp; hourly trend BTC 18 / 13 bp (but 2025–26: 1.2 / −2 bp
  — the gross edge collapsed, so no fee level rescues it).
* Gated (leverage-regime) books: small-perp funding 43 / 32 bp, X-sectional momentum 144 / 102 bp — robust to
  any realistic cost, because they trade 12–34× a year instead of 59–126×.
* Reference costs (approximate, venue schedules change): Binance USD-M taker ≈ 5 bp, maker ≈ 2 bp at entry
  level; plus spread/slippage ≈ 0.5–1 bp (BTC/ETH) to 5–20+ bp (small coins).
* Reading: only the ungated top-40 funding and X-sectional momentum books would need maker-only / VIP pricing
  (≤ 3 bp all-in, unrealistic for alts). Low fees are not the binding constraint for the strategies with the
  best evidence; the presence of the leverage regime is.

## F023 — The leverage-regime result is robust and specific to leverage (E037)
* All pre-declared variants reported. Funding thresholds 12–25%/yr: both H007 and H016 concentrate in ON
  days in 2020–22 and 2023–24 (2023–24 ON t: H007 2.45 / 2.75 / 1.78 / 1.55; H016 2.82 / 3.19 / 2.07 / 1.56 for
  12 / 15 / 20 / 25%); 10% is too loose (ON 43% of 2023–24 days, effects diluted).
* Alt-season alone (alts beating BTC over 30d): no concentration (H007 diff t −0.4 / −0.1).
* BTC bull market (above 200d MA): similar to leverage in 2020–22, but in 2023–24 (80% of days "bull")
  H007 ON only +67 bp (t 1.16) vs +456 bp under the leverage regime → the driver is expensive leverage
  (crowded leveraged longs), not uptrends.

## F024 — Daily paper-trading signal for the gated strategies (2026-11-30)
* `scripts/paper_signals.py` rebuilds both gated books daily from Binance daily archive files and logs
  the regime state and target positions (no orders). Scheduled daily at 12:00 local (Windows task
  `CryptoQuantLab_PaperSignals`); output `data/paper/`, `research/registry/paper_status.md`.
* Funding nowcast from premium-index klines (Binance formula, interval-aware: 31/112 tail perps settle
  every 4h): daily LEV corr 0.997 with actual funding and 100% ON/OFF agreement (Jan–Mar 2024).
* Equivalence vs research code on 2024-03-11 (ON day): H021a momentum book identical (46/46 positions,
  weight corr 1.000, same gross); H021b small-perp funding book corr 0.937, sign agreement 88% (nowcast
  error vs actual monthly funding). One documented deviation: tradability uses the perp's 01:00 price on
  D−1, because the day-D bar is unpublished when the signal is computed.

## F025 — Prices dip around large token unlocks; replicated through the 2025–26 holdout (H023, H024, E038)
* Data: DeFiLlama emission schedules (375 protocols) mapped to 110 Binance coins; events = cliff unlocks ≥ 2% of
  already-unlocked supply (~580 events 2018–2026).
* **H024:** market-adjusted CAR over days −5..+5: −3.0% (t −2.38, 2017–22), −1.8% (t −1.65, 2023–24), **−2.1%
  (t −1.82, 2025–26 holdout)**; medians −2.5% to −3.2%. First trading-relevant effect in the project to pass
  discovery, validation and holdout.
* Not specific to insider selling (H023 inconclusive; in the holdout community/airdrop unlocks fell more). The
  Miller split (non-shortable coins dip more) held in 2017–22 but reversed in 2023–24 when nearly all such coins
  had perps.
* Economics (short vs market, days −5..+5, net 30 bp): mean +0.7–1.5% per event, median +2.2–2.9%, hit 61–63%,
  but worst events −62% to −102% and the top 5 events carry 62–98% of profit → roughly Sharpe 0.5–0.9 annualized
  with tiny equal sizing, before funding. Real but modest and tail-heavy; prospective paper test P006.
* Caveat: unlock schedules are documented as of 2026-11-30 (possible later revisions).

## F026 — No tradable funding-settlement flow (H025, E039) — NOT SUPPORTED at discovery (2026-12-01)
* Hypothesis: perps drift against the paying side into each funding settlement and recover after.
* Discovery 2020–22 (top-100 perps, hourly, settlement-hour slope minus other-hour slope): pre-settlement
  −1.6 bp per rank unit, t −1.27 → registered gate (t ≤ −2) failed; validation not spent.
* A small post-settlement relief exists (+4.2 bp, t 2.94; BTC/ETH +1 to +4 bp in the hour after), consistent with
  payers reopening, but the tradable decile spread is ~2 bp gross per settlement versus ≥ 4 bp/side costs.
* Reading for M1': the settlement clock is a timing barrier too cheap to arbitrage around to leave a cost-
  covering edge; the funding effect lives in levels across all hours (H004), not in settlement timing.

## F027 — Expiry-window reversal not established (H026, E040) — NOT SUPPORTED at discovery (2026-12-01)
* Hypothesis: the BTC/ETH move in the 07:00–08:00 UTC settlement window on monthly expiry Fridays reverses.
* Discovery 2018–22: expiry minus control fade +0.23 σ, Welch t 1.15 (gate t ≥ 2) → validation not spent.
* Point estimates look economically large (fade +31 bp gross per event, 70% hit, 60 events; quarterly t 1.71) but
  with ~12 events a year the test lacks power; the CME window shows the same sign, weaker.
* The quarterly basis does not predict the window direction as the arbitrage-unwind story requires (corr +0.18).
* Possible use: a prospective paper log of the expiry fade costs nothing, but it would be weak evidence and is
  not registered.

## F028 — New Binance spot listings underperform by 20–30% over their first two months (H030, E044) — REPLICATED (holdout)
* From two days after the first trade to day 62, new listings lag the equal-weight top-200 market: log CAR −25%
  (2017–22, n 346), −15% (2023–24, n 100), −33% (2025–26 holdout, n 117), t −6.0 / −3.5 / −7.2. In simple returns
  −21% / −9% / −22%; 78–82% of listings end below the market in every period; every listing year is negative.
* Mechanism reading: attention-driven optimistic demand at listing, then steady selling by low-cost early holders
  (launchpool, airdrop, investors). Unlike H010/H024 the effect is not confined to unshortable coins: in 2025–26
  listings with a perp fell as much (−20.6% simple, t −6.2).
* The barrier that keeps it alive is the short side's cost: right-tail winners (worst short −225% to −396%) and
  crowded-short funding (shorts paid 8.7% on average in 2025–26). Perp short vs market net +11.6% per trade
  (median +21.8%, hit 73%) in the holdout, but only +2.7% (median +27%) in 2023–24, where tails dominated.
* The most exploitable effect found so far: a large, frequent (≈ 60 events a year with perps), replicated drift.
  Its weakness is the tail; a capped-loss version (stops or options) is the natural next design. Prospective P007.
* Caveats: 2017–18 events include new USDT pairs of coins already on Binance; log returns embed volatility drag
  (simple-return statistics reported alongside); the 2025–26 result used a loader fix (attempt 1 crashed).

## F029 — Perp-only listings drift down too, but their right tail makes shorting them ruinous (H032, E046)
* New Binance USDⓈ-M perps for coins with no Binance spot market lag the market from day 2 to day 62: log
  excess −26% (2023–24, n 20, t −2.8) and −18.5% (2025–26 holdout, n 196, t −2.1); median −23% to −34%; 70–80%
  end below the market. The H030 drift generalises to listings without spot buyers.
* In 2025–26 the simple-return mean is +7.4%: a few coins exploded (MYX ×29 in two months with shorts paying 139%
  funding; M ×8.6). A perp short of every listing lost −10.7% per trade on average despite winning 68% of the time.
  In 2023–24 it made +40% per trade (hit 80%).
* Reading: the typical listing fades, but the distribution of outcomes is lottery-like; the short side is paid a
  premium for carrying unbounded squeeze risk. Same barrier as F021/F028, more extreme. Not tradable without a hard
  loss cap; no prospective test registered.
* Book view (descriptive, from the registered runs' per-event outputs; 5% of capital per listing, short perp /
  long basket, P&L booked at exit): 2023–24 ≈ +4%/yr, Sharpe 0.16, max drawdown −37%; 2025–26 ≈ +37%/yr,
  Sharpe 1.9, max drawdown −10%. Strongly period-dependent; P007 will show which regime persists.

## F030 — Classic cross-sectional anomalies are absent (H027–H029, H033–H035), 2026-12-01
* Discovery gates failed for: scheduled linear-vesting "inflation" factor (t −0.04), betting against beta (t 1.29,
  leverage split reversed), volatility-managed BTC/ETH/top-20 (α t ≤ 0.3), retail long/short-ratio contrarian (t −0.8),
  nominal-price unit bias (t −0.1), Amihud illiquidity premium (t 0.2). Also F026/F027: funding-settlement and
  expiry-window timing.
* Contrast with what works: event-driven supply and attention shocks (token unlocks F025, new listings F028/F029)
  produce large, replicated drifts; slow-moving characteristics do not.

## F031 — Coin age is a strong cross-sectional factor: young coins underperform for months (H041, E054) — REPLICATED (holdout)
* Among Binance's top-200 coins, next-month excess return rises with the coin's age since its first Binance spot
  listing: FM slope +6.2%/month (2019–22, t 3.8), +3.9% (2023–24, t 1.8), +7.7% (2025–26 holdout, t 3.7). Oldest −
  youngest quintile +4.0 / +3.1 / +6.9% per month, net of turnover costs Sharpe ≈ 1.0 / 1.0 / 3.1.
* It is not just the listing drift (F028): restricted to coins listed more than 120 days earlier the slope is
  +5.8 / +3.5 / +8.2% (t 3.5 / 1.6 / 3.9). Young coins keep a supply overhang (vesting, early holders) and an attention
  premium that decays for many months.
* Survivorship: dropped coin-months are concentrated among older coins that crash before delisting; correcting
  lowers the spread by ≈ 0.3%/month (validation check). Caveat: 2017–18 listings carry their first-USDT-pair date.
* The most consistent cross-sectional result in the lab and directly tradable as a monthly long-old / short-young
  perp book (short leg needs perps; young coins usually have them since 2023). Prospective P008.
* Robustness (H041b): controlling for market beta strengthens the age effect (+6.7% t 4.4 in 2019–22; +4.6% t 2.2 in
  2023–24). In 2023–24 it paid only in down-market months (+9.0% vs −2.9%); in 2019–22 in both.
* Shape (descriptive, monthly excess return by age; 2019–22 / 2023–24): 60–180 d −3.0% / −3.7%; 180–365 d −1.7% / −2.0%;
  1–2 y +1.2% / −2.3%; 2–4 y +0.5% / −1.1%; > 4 y +4.3% / +0.5%. A gradient, not a post-listing cliff.
* Tradability: perp coverage of the youngest quintile rose from 0% (2019) to 94% (2024). Tail: 4% of young-leg
  coin-months more than doubled (max +1,009%, 2021); at 2.5% per name one such month costs ≈ 25% of the short leg —
  painful but bounded by diversification, unlike single-listing shorts.
* Funding (2023–24, by age quintile, monthly sum): young +0.71%, old +0.75% → the long-old / short-young perp book
  nets −0.04%/month in funding: negligible.
* Controls (H041c): with size and 1- and 6-month past returns in the same regression the age effect is +7.3% (t 3.6)
  in 2019–22 and +4.3% (t 2.0) in 2023–24. Not size, momentum or reversal. Supply overhang does not absorb it
  either (H042).
* **Correction 2026-12-01 (amendment A2, E069):** the quintile spreads and Sharpe ratios above were computed from summed daily *log* excess returns and overstate what a long-short book earns. In simple returns, see F034.

## F032 — Strategy synthesis of the replicated effects (descriptive, 2023–24 validation data), 2026-12-01
* Monthly books from registered runs' outputs: age book (oldest − youngest quintile, turnover cost ≈ 0.8 × 15 bp)
  +35.4%/yr, Sharpe 1.03, worst month −17.1%; listing short (5% per listing, perp vs basket) +4.1%/yr, Sharpe 0.15,
  worst −30.7%; unlock short (2% per event, days −5..+5) +2.9%/yr, Sharpe 0.86, worst −1.4%.
* Monthly correlations 0.04–0.29. Equal-weight mix +14.1%/yr, Sharpe 0.85, worst −13.7% — below the age book alone,
  because the listing short contributed noise in 2023–24 (it was strong in 2025–26: F028).
* Implication: the age book is the core candidate; unlock shorts are a small, steady diversifier; listing shorts are
  regime-dependent and tail-exposed. All three are in prospective paper tests (P006–P008); none is live.
* Not yet modelled: market impact for the youngest quintile (thin perps), borrow/short availability outside perps,
  and position limits on new perps.
* Capacity (2023–24): the youngest quintile is as liquid as the oldest in spot (median 30-day mean volume $9.6M vs
  $9.4M/day; 10th percentile $2.4M). At ≤ 1% of daily spot volume per name, 40 names allow ≈ $1M per leg per day
  even at the 10th percentile; perp volumes are usually larger. A multi-million-dollar book looks feasible.
* Liquid coins (H041d): within the top-50 by volume the age effect is larger — slope +7.9% (t 2.5) in 2019–22 and +8.1%
  (t 3.0) in 2023–24; oldest − youngest quintile ≈ +7% per month in both. The factor is not a small-coin artefact.
* **Correction 2026-12-01 (amendment A2, E069):** the quintile spreads and Sharpe ratios above were computed from summed daily *log* excess returns and overstate what a long-short book earns. In simple returns, see F034.

## F033 — The lottery effect: high idiosyncratic-volatility coins underperform (H048, E064) — REPLICATED (holdout)
* Next-month excess return falls with a coin's 30-day idiosyncratic volatility: FM slope −6.7%/month (2019–22, t −3.4),
  −6.6% (2023–24, t −3.4), −11.1% (2025–26 holdout, t −6.1). MAX (largest daily return in 30 days) likewise: −7.0 / −4.0 /
  −10.2% (t −3.2 / −2.4 / −7.1).
* Low − high IVOL quintile: +4.7%/month (2019–22, t 2.6), +5.3% (2023–24, t 2.9); net of turnover costs Sharpe 1.18 and 1.80,
  worst month −31.7% / −12.6% (descriptive, holdout not re-read).
* Relation to age (F031): distinct but overlapping (corr −0.13 to −0.26). Jointly, IVOL stays strong in every period; age
  stays significant in 2019–22 (t 2.8) and with MAX in the holdout (t 2.5), weaker next to IVOL in 2023–24 (t 1.0).
  Reading: retail lottery demand overprices volatile, recently spiking coins (young coins are often such coins), and
  there is an additional age component.
* Prospective P010 (IVOL book). With F031 this is the lab's strongest and most consistent evidence of an exploitable
  inefficiency; both sit on the short side of retail speculative demand.
* Liquid coins and combination (H048b): within the top-50 the IVOL slope is −9.6% (t −3.3) and −7.9% (t −3.5). An equal
  rank composite of age and low IVOL nets +6.4%/month (Sharpe 1.6) in 2019–22 and +4.5% (Sharpe 1.6) in 2023–24, steadier
  than either factor alone in 2019–22. Candidate core book; prospective evidence accrues through P008–P010.
* **Correction 2026-12-01 (amendment A2, E069):** the quintile spreads and Sharpe ratios above were computed from summed daily *log* excess returns and overstate what a long-short book earns. In simple returns, see F034.

## F034 — Correction: in simple (tradable) returns the age and IVOL books are weak (amendment A2, E069), 2026-12-01
* The age and IVOL *statistics* (FM slopes on log excess returns) replicate through the holdout, but log returns subtract
  roughly half the variance; the young / high-IVOL short leg is the most volatile, so log returns flatter the short side.
* Equal-weight quintile books, net of 15 bp per side, **simple returns** (2019–22 / 2023–24), top-200:
  age +0.8%/month (t 0.35, SR 0.15) / +1.1% (t 0.40, SR 0.26); low-minus-high IVOL −1.4% (SR −0.25) / +3.5% (t 1.28, SR 0.80);
  composite +1.9% (SR 0.35) / +2.3% (SR 0.46). Top-50: age +0.3% / +3.0% (SR 0.49); low IVOL +3.8% (SR 0.68) / +3.5%
  (t 1.72, SR 0.94); composite −1.1% / +2.9%. The same rows in log returns give the earlier +3–8%/month and SR 1.0–1.9.
* Medians stay clearly positive (+2.5% to +8.7% per month): the books win most months and lose big in a few, when
  young or volatile coins explode (worst months −35% to −167%). The short leg is short lottery tickets.
* Shortable-only perp books (E068, H051) agree: low IVOL −4.9%/month (2019–22) / +1.9% (2023–24, SR 0.43).
* Reading: much of the "lottery / youth" underperformance is volatility drag on the typical coin, not a reliably
  collectable mean return. High-IVOL and young coins have lower medians but a fat right tail that keeps their mean close
  to the others'. **Downgrade:** F031/F033 stay REPLICATED as statistical regularities in log returns; they are **not**
  established as economically viable long-short books. The holdout simple-return economics were not re-read; the paper
  books P008–P010 (simple returns) are the honest forward test.
* Tail-robust variants do not rescue it (H052, E070): a long-only tilt into the composite's top quintile beats the
  equal-weight universe by +1.1%/month (t 0.9) in 2019–22 and +1.9% (t 0.9) in 2023–24; inverse-volatility weighting of
  the long-short book gives +2.2% (t 1.0) / +1.8% (t 0.5). Point estimates are positive everywhere, but nothing reaches
  conventional significance in money terms over 2019–24.

## F035 — BTC options are usually priced above the volatility that follows, but the premium is fragile (H054, E072), 2026-12-01
* Binance's 30-day BTC volatility index exceeded the subsequently realized 30-day volatility by +8.4 volatility points on
  average in 2023-07..2024-11 (variance premium 0.080, t 3.42, 76% of days) and by +5.5 points in the 2025–26 holdout
  (0.036, t 1.47, 72% of days): positive in both, significant only in validation.
* A month-start short-variance payoff had Sharpe 1.9 then 0.7, with a worst month of −0.42 variance units in the holdout.
  The premium sits almost entirely in high-implied-volatility periods.
* Reading: a classic variance risk premium with crash exposure, as in equity markets; not established as a reliable
  inefficiency. Option bid-ask costs are not in the public data, so net economics are unknown.

## F036 — Session-4 sweep: six more ideas fail, one premium is fragile (H049–H057), 2026-12-01
* Rejected at discovery: hourly realized skewness (t −1.5; nothing beyond IVOL), 30-day funding level (t −0.8), tail-robust
  age + IVOL books (long-only tilt t 0.9), factor books outside leverage regimes (t −0.05), BTC open-interest build-up
  (t −1.2, ETH opposite sign), pre-FOMC drift in BTC (t 1.76; the post-hoc top-50 version then failed validation, −40 bp).
* Not replicated in validation: intraday same-hour periodicity (+1.8 bp/hour, t 4.2 in 2019–22 → +0.4, t 0.9 in 2023–24) —
  one more hourly regularity that faded after 2022.
* The IVOL and age factors are not confined to unshortable coins (H051): in 2023–24 IVOL was strong inside the shortable
  group (t −4.0). The barrier to harvesting them is the short leg's right tail, not the short-sale constraint.
* BTC's variance premium (F035) is positive in both periods but significant only in validation.

## F037 — New data types, same answer: depth, margin pools and stablecoin supply carry no tradable signal (H058–H061), 2026-12-01
* **Order-book depth (Binance perp `bookDepth`, from 2023):** the ±1% bid/ask imbalance at the end of an hour predicts the
  next hour's BTC/ETH return only weakly (mean t 1.42, below the 2.0 bar) and not at all once the hour's own return is
  controlled for — the book mostly mirrors the last move. Gross edge ≈ 0.5–1.3 bp per active hour against 5 bp per side:
  a −110% to −140% per year taker strategy (H058).
* **Capacity of the new-listing short (H059):** within 1% of mid, newly listed perps hold a median $321k of bids at entry
  (10th percentile $138k). A $100k position costs ≈ 34 bp round trip in market impact, $250k ≈ 84 bp. Liquidity is not the
  binding constraint up to ≈ $100k per event; the thin, squeeze-dominated mean is (validation mean +0.96% before impact,
  +0.62% at $100k; median ≈ +26%).
* **Coin-margined vs USDT-margined perps (H060/H060b):** the funding gap between Binance's two margin pools is 1–5% a year
  in absolute size, flips sign a third of the weeks, and costs more to follow than it pays (−0.6 bp/week, t −0.4). The
  post-hoc static pair's validation +17.8 bp/week (t 1.12) is price noise between illiquid alt contracts, not carry
  (funding part ≈ 1%/yr). The two pools are well arbitraged.
* **Stablecoin net issuance (H061, DefiLlama):** weekly growth of stablecoin supply does not predict next-week BTC returns
  (slope negative, t −1.86; USDT alone t −1.22; no year positive and significant). The "dry powder" story finds no support
  at weekly horizons in 2018–22.
* Reading: three new public data types replicate the lab's pattern — signals that are plausible in theory are either
  absent, already reflected in the last price move, or smaller than costs. Perp delistings (the mirror of F012/F013) are too
  rare to test (< 10 events with continuing spot trading by 2024).
* **Option costs (H062, E080, added to F035 on 2026-12-01):** Binance's 2023-05..10 option quote archive puts the cost of
  selling a 30-day at-the-money BTC straddle and delta-hedging it at ≈ 1.6 volatility points (half-spread 0.5, taker fee 0.3,
  hedging 0.8). Against a gross premium of +8.4 (2023–24) / +5.5 (2025–26) points, costs are not what stands in the way;
  the crash months are. Forward paper scoring: P011.

## F038 — The variance premium is a property of crypto options, not just BTC (H063); two more cross-sectional/rotation ideas fail (H064, H065), 2026-12-01
* ETH's 30-day implied variance exceeded the variance that followed by 0.058 (t 2.19) in 2023-07..2024-11: +6.0 volatility
  points on average, positive on two days in three, month-start Sharpe 1.0 and a worst month of −0.45 — the same shape as
  BTC (F035), slightly smaller. ETH option costs (≈ 1.8 vol points all-in, 2023 quotes) leave ≈ +4 points. With BTC's
  holdout premium positive but insignificant, the honest status is "a crash-exposed risk premium present in both coins";
  forward paper scoring: P011 (BTC) and P012 (ETH).
* Alt-season persistence (H064): the equal-weight top-50 altcoins' 28-day performance against BTC does not predict the next
  28 days (t 0.34; only 2019 shows persistence). Rotation is not slow enough to time with a simple trend rule.
* Leverage share of trading (H065): coins whose perp volume is large relative to spot drift −2%/month in 2020–22 (t −1.1),
  but this is mostly their higher volatility and youth (−1.0%, t −0.4 with those controls).

## F039 — Round numbers: crossings reverse rather than cascade, and even that faded (H066, H066b), 2026-12-01
* The FX stop-loss-cascade story (Osler) predicts that hourly moves through a round price ($1,000 BTC, $100 ETH) continue.
  In 2018–22 they did the opposite: crossing moves reversed 5.6 bp more in the next hour than equal-size moves that did not
  cross (t −3.4, every year negative), and near-misses continued.
* The post-hoc reversal held in 2023 (t −3.3) but vanished in 2024 (+0.9 bp); validation t −1.37 overall. A 4-hour fade
  earns ≈ 3 bp gross against a 10 bp round trip. Another hourly regularity that was real, small, and is gone.

## F040 — Three conditioning ideas fail: leverage does not shrink the variance premium, seasonality and entry funding say nothing (H067–H069), 2026-12-01
* **Leverage and the variance premium (H067):** in 2023–24 the BTC and ETH variance premium was *largest* after high-funding
  weeks (forward premium 0.12 / 0.10 in the top funding tercile vs 0.09 / 0.07 in the bottom); slopes t 0.6 / 0.06.
  Skipping high-leverage months would have cut BTC's short-variance Sharpe from 1.9 to 0.6. P011/P012 stay unconditional.
* **Calendar seasonality (H068):** a coin's return in the same calendar month of earlier years does not predict this month
  (t −0.5, 2019–22).
* **Crowded-short listings (H069):** negative funding when the listing short is entered does not mark worse outcomes
  (t 0.6 over 82 events); the largest squeeze came with positive funding. The listing short's tail is not forecastable from
  funding.
* **Addendum — unlock-short capacity (H070, 2026-12-01):** coins with large unlocks have deeper perp books than new listings
  (median $698k of bids within 1%); a $100k short costs ≈ 25 bp round trip in impact, $250k ≈ 57 bp. With a 2–3% edge before
  costs, ≈ $100k per event is the practical size (P006 sizing note).

## F041 — Stablecoin-pair premia and trading sessions carry no BTC signal (H071, H072), 2026-12-01
* The USDT premium over USDC on Binance (a gauge of offshore demand for USDT) does not predict BTC over the next week
  (t 0.97, 2019–22); the raw level points the other way (t −2.05).
* BTC does not earn its return outside US hours: the gap is +0.7 bp/hour (t 0.64) with no consistent sign by year; staying flat
  during US hours cut the annual return from 31% to 8%.

## F042 — Three classic anomalies from equity and FX lore do not transfer: CME gaps, the 52-week high, downside beta (H073–H075), 2026-12-02
* "CME gaps get filled" is true only in the sense that a random walk revisits nearby levels: weekend BTC moves fill 74% of the
  time vs 60% for equal-length weekday windows, but both are at or below the random-walk fill odds for their size. The weekend
  move does not reverse over the CME week (slope +0.13, t 0.61). Fading gaps > 1% wins 68% of trades yet loses on average
  (−0.75%, worst −33%): a high hit rate is not an edge.
* Nearness to the 52-week high (George & Hwang) predicts nothing alone (t 0.59, 2020–22). Controlling for past return, IVOL and
  age it looked significant (t 2.03), but that post-hoc version failed in 2023–24 (t 0.13).
* Downside beta to BTC carries no premium (t −0.40), alone or beyond ordinary beta. Alts do fall harder with BTC than they rise
  (median β− 1.42 vs β 1.12), but the market does not pay for it at a one-month horizon.
* IVOL keeps appearing as the dominant control (t −3.2 to −3.8 in both partitions), consistent with F033.

## F043 — Hourly pumps in small coins reverse: replicated in all three partitions, but the shortable version barely pays (H076–H078), 2026-12-02
* An hour in which a coin rises > 15% on > 10× its usual volume (median +21% on ~70–110× volume) is followed by a 72-hour fall
  relative to BTC of 8.0% (2018–22, t −5.2), 8.2% (2023–24, t −9.9) and 11.4% (2025–26 holdout, t −10.9); about 75–80% of
  events fall. Most of the giveback starts in the very next hour (−2.5% to −3.7%), and entry here is one hour after the pump bar.
* The money is harder: shorting the perp (one hour after the pump, BTC-hedged, 50 bp round trip) made +2.4% per trade in 2023–24
  with a monthly t of 1.89 — below the bar. Two frictions explain most of the gap from the spot-based estimate (+5.4%):
  shorts *pay* about 1% funding over the 72 hours (everyone wants to short a pump), and the perp has already given back more of
  the pump than spot by the time you can enter. Single trades lose 100–150% of notional. Forward-scored as P013.
* Liquid coins show no weekly reversal (t −0.16), and high-volume moves reverse *more* than low-volume ones (t −1.49, opposite
  to the equity result) — consistent with attention-driven, not information-driven, volume in crypto.
* Mechanism fit (M1'): in 2018–22 the reversal was cleanest where no perp existed (t −12.8 vs −1.7); by 2025–26 most pumped coins
  already had a perp and the reversal persists there too, so cost and tail risk, not the inability to short, now keep it alive.

## F044 — Crashes in small coins: no rebound, apparent continuation, broken by one market-wide cascade (H079–H081), 2026-12-02
* A one-hour crash of more than 14% on a volume burst does not rebound (the registered H079 prediction failed, t −2.42 the
  other way). Crashes kept falling over the next three days by about 9–10% vs BTC in 2018–22 and 2023–24 (t −2.4, −9.1), and a
  BTC-hedged perp short after them made +3.6% per trade in 2023–24 (monthly t 4.45).
* The 2025–26 holdout broke it. On 2025-10-10, a market-wide liquidation cascade produced 290 qualifying "crashes" in one day, and
  they rebounded about 19%. That day turned the event-weighted mean positive (+2.6%) while most other days still showed
  continuation (−7.5%). The perp short lost 11% per trade with a worst trade of −674%. Verdict by the frozen rule: not replicated,
  and the short is dangerous exactly when many coins crash together. The idiosyncratic version is forward-scored as P014.
* Perps do not lead spot by more than an hour: spot closes the basis gap within the next hour (t 26), then nothing (t −1.1); the
  one-hour gap (12 bp) is below round-trip costs.
* The pump giveback (H078) is a three-day effect: from day 4 to day 30 pumped coins are flat on average (t −0.25).

## F045 — Volume without price, and price without volume, say little (H082, H083), 2026-12-02
* An hour of > 10× normal volume with no price change is followed by a small decline (−0.9% over three days vs BTC, t −3.0), not
  the rise that "stealth accumulation" predicts; in simple returns it is nothing (t −0.6). Volume bursts in small coins look more
  like distribution or wash activity than informed buying.
* Hourly jumps > 15% without a volume burst are rare (30 in five years); they also fall back in the next hour, and too few exist
  to tell whether the H078 pump reversal needs the burst.

## F046 — DeFi fundamentals (TVL, fees) do not predict token returns at a monthly horizon (H084–H086), 2026-12-02
* First non-price data source for the cross-section: DefiLlama TVL for 303 Binance tokens (243 protocols, 60 chains) and daily fees.
* TVL growth: +1.5% a month (t 0.3) in 2021–22, sign flipping between years. Fee growth: +3.8% (t 0.9) in 2023–24. Fees relative to
  price versus the token's own history ("cheap"): +0.4% (t 0.1). Fee data covers too few tokens before 2023 to test earlier.
* In every specification the controls behaved as before: high-IVOL tokens did worse (t −1.0 to −2.2), echoing F033.
* Caveats: DefiLlama histories are revised after the fact (not point-in-time), symbol matching is by ticker, and without market-cap
  history (CoinGecko unreachable) no cross-sectional valuation ratio could be built. Even with those biases favouring a finding, none appeared.

## F047 — Retail clientele measured by trade size carries no premium (H087, H088), 2026-12-03
* Average trade size (USD volume per trade; median $248) is mostly a liquidity measure (rank correlation 0.83 with volume). Beyond
  volume it does not predict next-month returns (t 0.2), nor does a recent fall in ticket size (t −1.0, wrong sign).
* Hack events were also considered: DefiLlama lists only 62 hacks for Binance-matched tokens, too few for a registered event study.

## F048 — Binance quarterly futures price future funding without bias (H089), 2026-12-03
* Over 16 BTC and ETH quarterly contracts (2021–22), the annualized basis averaged 9.8% and the perp funding actually paid until
  expiry 10.3%: shorting the quarterly against a long perp earned −1.1% a year (t −0.7). No term premium; the dated contract is a
  fair forecast of funding. The worst cycles (−6.5%) were the 2021 Q1 contracts, when funding outran the basis during the bull run.
* Technical lesson: Binance quarterlies settle at 08:00 UTC on expiry day, and the archive's last daily candle closes at that
  settlement price; matching it to a midnight perp price creates a fake 5–10% "premium".

## F049 — The pump reversal is its own effect; the three event shorts do not stack safely (H090, H091), 2026-12-03
* Pumps in coins listed more than a year earlier reverse as much as any (−8.6% in 2018–22, −8.3% in 2023–24; t −3.9 and −9.8),
  so H078 is not the new-listing fade under another name.
* Putting the listing, unlock and pump shorts in one monthly book (2023–24) made things worse, not better: one listing short
  (ORDI, late 2023) lost about four times its stake, and in a month with few listings that single name was the whole sleeve.
  The pump short was the steadiest sleeve (Sharpe 1.4, worst month −8%). Any combination needs fixed small sizes per name and
  hard loss caps, not equal monthly budgets.

## F050 — The pump short has no robust timing, and volume collapses predict nothing (H092, H093), 2026-12-03
* Shorting the perp after pumps made roughly nothing in 2020–22 at every entry delay (1, 6, 24 hours) and holding period
  (24, 72 hours): per-trade means −1.9% to +0.02%, despite medians of +1% to +4% and hit rates near 60%. The rare squeeze
  (worst trade −448%) eats the typical win. The best 2020–22 cell earned +0.4% per trade in 2023–24 (t 1.2). The one positive
  result for the perp short (H078-S, 2023–24, +2.4%) is not backed by the earlier period: P013 should be expected to struggle.
* Coins whose volume collapses to under 15% of normal are rare in this universe (31 in five years) and did not underperform
  (+0.4%, t 0.3), nor were they delisted more often than normal-volume coins.

## F051 — The Coinbase premium faded out; weekends do not favour altcoins enough (H094, H094b, H095), 2026-12-03
* New data: Coinbase BTC-USD daily closes (fetched through the browser; the shell is blocked). The Coinbase-over-Binance premium,
  a widely watched "US demand" gauge, predicted BTC's next day in 2018–22 (t 2.4) and in 2023–24 (t 2.2, a long/short rule made
  32% a year), then not in 2025–26 (t 0.6; the rule made 7% a year). The premium itself shrank from a 57 bp standard deviation
  (2018–22) to 6 bp (2025–26), as cross-venue arbitrage tightened. A classic case of an edge that decays once well known.
* Altcoins beat BTC by about 0.2% a day more on weekends than on weekdays (2019–22, positive every year, t 1.4), not enough to pass,
  and a weekend-only long-alts/short-BTC trade lost money in simple returns because alts lag BTC on average.

## F052 — The "Coinbase effect" fades afterwards, but not reliably enough to trade (H096), 2026-12-03
* Coins already trading on Binance rise into their first Coinbase trading day (+24% over the prior ten days in 2019–22, +22% in
  2023–24) and lag BTC over the next 30 days: −10.6% (t −2.6), −25.3% (t −6.3), −13.9% (t −1.2) in the three periods, with about
  70–87% of coins falling. The fall is fastest in the first five days (−3.5%, −8.4%, −7.6%).
* It fails the holdout bar because a few listings ran hard the other way, and that is also why the money is thin: a BTC-hedged perp
  short made −0.8%, +14.7% and +1.0% per trade in the three periods, with single trades losing up to 327%. In 2025–26 the run-up
  before listings disappeared (+2.5%), suggesting the anticipation trade itself has been competed away.
* Forward-scored as P015 (statistical only).

## F053 — Two standard on-chain signals predict nothing (H097, H098), 2026-12-03
* New data: Coin Metrics Community API (public). Net exchange inflows of BTC and ETH, the classic "coins moving to exchanges to be
  sold" signal, did not predict 7-day returns in 2018–22 (BTC t −0.88, ETH t +0.07); the BTC sign was negative only in 2021–22.
* On-chain MVRV (market cap over holders' aggregate cost basis) did not sort ~36 coins a month in either direction (t −0.79), and
  once past returns are controlled it is exactly zero: on-chain cost basis is, for prediction, just another way of measuring past
  price moves.
* Both use the provider's current vintage (address labels are revised backwards), which would if anything flatter them.

## F054 — Pairs trading fails on the same short-side tail as every other short book (H100), 2026-12-03
* The textbook distance method (pair coins whose prices tracked each other for six months, bet on reconvergence after a 2σ split)
  earned −1.8% a month on committed capital in 2019–22 (t −0.7). Half the trades never reconverged within 90 days.
* It made small gains in calm years (2019, 2020, 2022) and lost heavily in 2021, when coins that had tracked an old large cap
  broke away for good (MATIC ×12 and BNB ×7 in one quarter, while the pairs book was short them). Divergence in crypto is often
  a regime change in one coin, not noise; the same squeeze tail sank H009-S and H011-S.

## F055 — "Buy the liquidation cascade" does not pay on average (H101), 2026-12-03
* 96 hours in 2018–22 in which the equal-weight top-100 altcoin basket fell 4% or more: over the next three days the basket made
  −0.3% on average (t −0.2). Most cascades bounced (median +2%, 58% positive), but the cascades that opened a real crash (May 2021,
  January 2022, LUNA, FTX) fell another 15–56% and cancelled the bounces. The rebound seen on 10 Oct 2025 (H079b) is one draw from
  this distribution, not a rule. Together with H079 (coin-specific crashes continue), neither crash type reliably reverses.

## F056 — The Upbit listing spike gives back within five days, and a short over those five days paid in every period (H099/H099b), 2026-12-03
* New data: the first KRW trading day of every Upbit market whose coin trades on Binance (203 markets, via the browser). On the
  listing day the coin jumps 16–23% against BTC on Binance; over the next five days it gives back 7–11%, in 78–83% of listings, in
  2018–22, 2023–24 and the sealed 2025–26 holdout (t −6.6, −3.4, −7.2).
* The registered 30-day fade (H099) failed in 2018–22 (+2.4%); the five-day giveback was spotted there and passed a stricter
  validation and then the holdout. A BTC-hedged perp short held for those five days made +2.9%, +4.9% and +5.6% per trade, with the
  worst trade −37%, −36%, −20%: the short window avoids the squeezes that ruin 30-day event shorts (worst −136%).
* Same shape as the Coinbase listings (H096: days +1..+5 −3.5%, −8.4%, −7.6%). Secondary-venue listings to retail look like a
  short-lived demand spike rather than news. Caveats: only markets still listed today (biases against the fade), relistings
  included, and entry assumes the listing is known by the UTC close of day 0. Forward test P016.

## F057 — The Korean listing giveback needs a listing spike: Bithumb listings have neither (H104), 2026-12-03
* Bithumb, Korea's second exchange, opened won markets for 44 Binance coins in 2018–22 (excluding coins Upbit listed within ten
  days). On the listing day the coin rose only +2% against BTC (Upbit: +16–23%), and the next five days showed no reliable giveback
  (−2.2%, t −1.1). The H099b effect is not "Korean listings" in general; it is the reversal of the specific demand spike an Upbit
  listing creates, which fits the H099b result that the giveback is largest after the biggest spikes.
* Other new data this session that led nowhere: Wikipedia attention (H103) could not be tested, because the pageviews API counts only
  an article's current title and most coin articles were renamed in 2021–24.

## F058 — Expensive leverage does not predict BTC weakness (H106); and the Upbit short holds $250k per event (H105), 2026-12-03
* When BTC perp longs paid more funding than usual (z-scored against the past six months), BTC's next week was no worse in 2020–22
  (t +0.2; level and market-wide versions also flat). Altcoins did slightly *better* (t +2.3, wrong sign): high funding marks
  leverage-fuelled rallies that keep going for a while, not tops. Funding is a regime marker (H020), not a timing signal.
* Capacity of the Upbit five-day short (P016), from 2023–24 order books: median $519k of bids within 1% at entry; $250k per event
  costs about 0.5% round trip, leaving roughly +5.8% (log) of the +6.6% edge. At ~26 listings a year that is a small book
  (≈ $0.35M a year before tail risk), but the first in this lab whose edge clearly exceeds its costs at a useful size.

## F059 — The Upbit giveback starts within hours of the listing (H107), 2026-12-03
* Upbit opens KRW trading between 02:00 and 11:00 UTC. Most of the coin's day-0 jump on Binance (+13% on average) happens before
  that first trading hour, i.e. between the announcement and the opening; after it, the coin already drifts −3.2% vs BTC by the UTC
  close (89% of 36 listings in 2018–24, t −3.2), reversing about a third of the day's peak gain.
* Entering one hour after the opening instead of at the UTC close would have captured −10.8% through day 5 instead of −7.6%. Since
  the holdout is spent, this is forward-tested as P017 alongside P016.

## F060 — Korean bad news does not reverse like Korean good news (H108), 2026-12-03
* New data: all 6,072 Upbit announcements (2017–26); 93 "investment warning" designations (delisting reviews). In 2019–22, 15 warned
  coins also traded on Binance: they fell 5% against BTC on the day, kept falling −4.2% from one hour after the notice to the UTC
  close (t −6.6), and did not rebound over the next five days (−0.3%). The H099b listing giveback has no mirror image: a warning is
  news about the coin, not just a Korean flow shock.
* The intraday continuation could not be checked in 2023–24 (only 3 warned coins traded on Binance), so it was not taken to the
  holdout; it is forward-tested as P018.

## F061 — Binance leads, it does not overshoot (H109), 2026-12-03
* Comparing each coin's Binance spot price with its perp index (a multi-exchange composite) at 00:00 UTC: the gap is tiny (median
  2.7 bp) and an unusually high Binance premium did not predict a weak next week (t +0.3, 2020–22). If anything the coin rose the
  next day (t +2.5): Binance's order flow is where prices move first, not a local crowd that overpays. Unlike Upbit's won market,
  Binance is not a segmented venue, so the H099b-style local demand reversal has no counterpart here.

## F062 — EMD's apparent forecasting power is look-ahead (H110), 2026-12-03
* Empirical Mode Decomposition (Huang et al. 1998) used as a trend filter on the top-50 coins in 2019–22: computed the way a trader
  would (trailing 512 days, read at the last point), it did worse than the plain multi-horizon trend filter (Sharpe 0.35 vs 0.77,
  drawdown −31% vs −12%; difference −0.43%/month, t −1.2). On BTC alone it matched a 200-day moving average exactly (Sharpe 0.73).
* The same rule applied to a decomposition of the whole series, the usual shortcut in published EMD forecasting studies, looks
  excellent: Sharpe 1.24 and +21% a year of alpha (t 4.2). The +2.0%/month gap (t 3.8) is pure look-ahead: the spline envelopes at
  each date are shaped by the turning points that came after it. Treat any EMD/HHT trading result that does not decompose
  point-in-time as unproven.

## F063 — A Binance delisting notice is under-reacted to: exit at once (H111/H111v), 2026-12-03
* New data: Binance's announcement archive (48 spot-delisting notices, 2021–26, publish times to the minute). Coins drop 24–38% in the
  announcement hour, then keep falling: days +1..+5 vs BTC −12.4% in 2023–24 (36 coins, t −3.1) and −24.1% in the 2025–26 holdout
  (81 coins, t −4.3); from the day-0 close to removal they lose a further 60–72% (log). 2021–22 had too few USDT-quoted cases to test.
* Holders who wait for a bounce lose much more; the first close after the notice was a far better exit than any later one.
* Shorting it does not work: a 5-day perp short won 78% of the time (median +14.6%) but one squeeze lost 328%, leaving +1.6% on
  average — delisted coins' shrinking float makes them squeeze-prone. Same lesson as every other short book in this lab.

## F064 — Binance's monitoring tag looks like the delisting effect one step earlier, but is not yet proven (H112), 2026-12-03
* In 2023–24, the 34 coins Binance added to its "Monitoring Tag" fell 13% against BTC on the notice day and another 12% over the next
  five days (91% of coins, all five notices); 85% were later delisted. A five-day perp short made +6.9% per trade with a worst trade
  of −7.6% (13 coins with perps).
* Five notices are too few for the registered statistic, so this stays unproven; the 2025–26 data was left unread and the effect is
  forward-tested as P020. Together with H111v: Binance's own risk warnings are under-reacted to.

## F065 — Losing the perp does not make a coin overpriced (H113), 2026-12-03
* Mirror test of H010 (coins fall once they become shortable): when Binance removed a coin's USDT perp but kept spot trading (13 coins,
  9 notices in 2022), the coin did not rise. A brief squeeze in the notice hour (+14% on average, not significant) was followed by a
  −5.5% drift over five days (85% of coins). A perp delisting is read as a sign the coin is fading; it does not create a binding
  short-sale constraint, since margin borrowing and other venues remain. The short-constraint mechanism (M1') bites at the first
  arrival of shorting, not at its partial removal.

## F066 — Farmed (Launchpool) tokens fade no more than other new listings (H114), 2026-12-03
* Binance Launchpool tokens are given to BNB stakers before listing, so many holders are farmers expected to sell. In 2020–22 the 20
  Launchpool listings lost 36% against the market over days 2–62, the other 185 listings 31%: a difference of 6 points, well within
  noise (t −0.6). The new-listing fade (H030) is general; how the tokens were first distributed does not change it measurably.

## F067 — After a DeFi hack the token drops at once; the month after is mixed, except perhaps for large hacks (H115/H115v), 2026-12-03
* New data: DefiLlama's hacks database (1,388 incidents), 24 hacks ≥ $1M on tokens traded on Binance in 2018–24. The token falls
  5–7% against BTC on the hack day, but the following month was not reliably negative: −3% (2018–22, 8 events) and −7.5% (2023–24,
  t −1.7, short of the bar). The perp short won 75% of the time but lost 141% once.
* Large hacks look different from small ones (2023–24: −22% vs +7% over the month after), a pattern found after looking; it is
  forward-tested as P021 (hacks ≥ $10M) with the 2025–26 data left unread.

## F068 — When funding hits its cap, the squeeze keeps going for a few days (H116, inconclusive), 2026-12-04
* Binance moves a perp to 4- or 1-hourly funding when the capped rate cannot clear one-sided positioning. In 2023–24 only 16 perps
  switched after a normal 8-hour history (too few for the registered test). Against the contrarian prediction, the crowded side kept
  winning over the next three days: mostly short-crowded coins that rose another ~13%. A contrarian trade lost 6% on average. Extreme
  funding is not a fade signal on this evidence — consistent with H106 (high funding marks continuing rallies) and with the short
  books' squeeze problem.

## F069 — Korean access is not a lasting mispricing; only the listing spike is (H117), 2026-12-04
* Coins already trading on Upbit's won market did not underperform the rest of the top 200 in 2019–22; they did slightly better
  (+1.8% a month, t 1.5), entirely because Upbit lists older and calmer coins, which outperform anyway (with age and volatility
  controlled: −0.8%, t −0.4). The Korean retail effect is a short event (H099b: the listing spike reverses within five days), not a
  persistent premium.
