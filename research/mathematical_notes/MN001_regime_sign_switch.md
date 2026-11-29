# MN001 — A two-component model of the volatility-regime sign switch (H003)

Status: theoretical derivation (not yet empirically tested beyond the binary H003 statistic).

## Model

Hourly log return as the sum of an information component and a liquidity component:

  r_t = a_t + ℓ_t,
  a_t = φ a_{t−1} + η_t,            0 < φ < 1   (slow diffusion / under-reaction → persistence)
  ℓ_t = ε_t − θ ε_{t−1},            0 < θ ≤ 1   (price pressure that partially reverts)

with Var(η) = σ_η², Var(ε) = σ_ε², independent. Stationary variances:
  Var(a) = σ_η²/(1−φ²) ≡ σ_a²,   Var(ℓ) = (1+θ²) σ_ε².

Lag-1 autocovariance: γ₁ = φ σ_a² − θ σ_ε².
Lag-1 autocorrelation:

  ρ₁ = (φ σ_a² − θ σ_ε²) / (σ_a² + (1+θ²) σ_ε²).

Let s = σ_ε²/σ_a² be the liquidity share. Then

  ρ₁(s) = (φ − θ s) / (1 + (1+θ²) s),   dρ₁/ds = −(θ + φ(1+θ²)) / (1+(1+θ²)s)² < 0.

ρ₁ is strictly decreasing in s and changes sign at s* = φ/θ.

## Link to volatility

If σ_a is roughly stable while liquidity shocks scale with market stress (forced flows,
deleveraging, thin books), then total variance σ² = σ_a² + (1+θ²)σ_ε² rises with s, so high
measured volatility ⇔ high s ⇔ lower (possibly negative) ρ₁. This gives the observed pattern:
momentum in calm regimes, reversal in turbulent ones.

## Testable predictions (distinguishing from alternatives)

1. **Monotonicity:** E[slope | vol decile] should decline smoothly with volatility, not jump at the
   median. (Binary H003 cannot see this.)
2. **Horizon structure:** the reversal component has memory 1 (MA(1)), the persistent component
   decays geometrically. In high vol the short-horizon slope should be most negative at H = 1 and
   recover toward the momentum value as H grows; in low vol slopes should rise with H up to ~1/(1−φ).
3. **Volume:** if ℓ is liquidity *demand*, high vol *with* high volume relative to depth (or high
   taker imbalance) should show more reversal than high vol with low volume (pure news).
4. **Symmetry:** the model is sign-symmetric. A liquidation-cascade explanation predicts
   asymmetry — reversal concentrated after down-moves in perps with high open interest.
5. **Spot vs perp:** if ℓ originates in perp deleveraging, reversal should be stronger in perp
   prices and in periods following large open-interest drops.

Predictions 1, 2 and 4 can be tested on discovery data immediately (holdout spent for this family;
confirmation must be prospective).

## Empirical check (E010, discovery 2018–2022, exploratory) — added 2026-11-29

* Prediction 1 (monotone decline in vol): **supported** — Spearman(decile, slope) −0.56 … −0.81
  (6 asset×horizon cases). Not smooth: the calmest decile carries most of the continuation.
* Prediction 4 (sign symmetry): **contradicted** for the high-vol leg — reversal after down-moves
  only. Revised model: ℓ_t has a sign-dependent component, e.g. ℓ_t = ε_t − θ·max(−ε_{t−1}, 0)·…,
  i.e. transient *selling* pressure (liquidations, stop cascades, margin calls) that reverts, while
  buying pressure in high vol is closer to informative. Next test: condition on perp open-interest
  drops / liquidation proxies (requires `metrics` data) and compare spot vs perp.

## Update after E011/E011b (2026-11-29)

**Liquidation overshoot rejected for BTC/ETH** (H005): high-vol down-move reversal does not
concentrate in hours with sharp OI declines. Two remaining candidate mechanisms:

1. *Standardization artifact?* Ruled out analytically: y_{t+1} = r_{t+1}/σ_t with σ_t ∈ F_t, so
   under a martingale E[y_{t+1} | F_t] = E[r_{t+1} | F_t]/σ_t = 0 for any σ_t, including under the
   leverage effect (asymmetric variance response changes second moments, not the conditional mean).
   Note the sign-flip null does *not* preserve the leverage effect, but it does not need to for a
   test of the conditional mean.
2. *Volatility feedback* (Campbell & Hentschel 1992; French, Schwert & Stambaugh 1987): a positive
   vol shock raises required returns, so prices fall now and expected returns rise afterwards.
   In this model the "reversal" is a time-varying risk premium, not liquidity provision.
   Distinguishing predictions: (a) rebound size scales with the *increase* in σ (Δlog σ_t), not with
   |u_t| per se; (b) it is a market-factor phenomenon — present in BTC and in alts' beta component,
   absent in BTC-residual returns; (c) it should appear after down-moves only (the leverage effect
   makes down-moves the vol-raising ones), which matches E010.
3. *Inventory absorption by spot liquidity providers* (Grossman–Miller): predicts rebound scales
   with volume/depth imbalance and is faster (minutes) — testable with aggTrades.
