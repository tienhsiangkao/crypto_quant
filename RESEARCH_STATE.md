# RESEARCH_STATE — authoritative continuity document

Last updated: 2026-11-29 (session 2). Earlier conclusions are preserved in
`research/findings/FINDINGS.md` and the registry; this file is the current snapshot.

## 1. Current research questions
1. **Where does exploitable inefficiency survive after the 2022 regime break?** Every unconditional
   predictor and simple premium on liquid coins decayed (see §3). Working theory M1: inefficiency
   persists where arbitrage capital is thin.
2. **Is the long-tail winner fade (H009) executable?** Recently pumped coins in volume ranks 51–200
   underperform by ~1%/week (replicated 2023–24 on the decile statistic). Requires shorting via perps;
   funding paid on shorts and squeeze risk are the open questions. E021 spec frozen.
3. Mechanism of H003 (vol-regime sign switch): liquidation story rejected; volatility-feedback vs
   spot liquidity absorption remain.

## 2. Phase
Phase III (mechanism families). Families examined: hourly momentum/reversal/vol-regime, funding
(cross-section and carry), OI/liquidations, cross-sectional momentum (top-50 and long tail).
Not yet: microstructure (aggTrades), cross-exchange, event studies (listings/unlocks), options.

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
| M1 | Inefficiency ∝ 1/arb capital | — | — | — | Supported qualitatively (tail effect alive, top-50 dead) |

Prospective (scored from 2026-11 data): P001 (H003), P002 (H002), P003 (rf-aware carry).

## 4. Active experiments
* Tail perp download (374 symbols, 1h klines + funding) → build → run E021 discovery → register
  H009-S criteria → validation → (if pass) single holdout run. Spec frozen in commit b92f473.

## 5. Dataset inventory (Binance archive, SHA256-verified; provenance `data/manifests/`)
| Dataset | Coverage | Notes |
|---------|----------|-------|
| Spot 1m BTCUSDT/ETHUSDT/ETHBTC | 2017-08..2026-10 | |
| Spot 1h, **588-symbol USDT universe** | listing..2026-10 | list scraped via browser 2026-11-29; excludes leveraged, stable/fiat, wrapped/gold, tokenized equities |
| USD-M perp 1h + funding | 87 symbols (2020-01..) + 374 tail symbols (downloading) | spot→perp map incl. 1000x contracts |
| USD-M metrics (5-min OI, ratios) | BTC 2020-09.., ETH + 20 alts 2021-12.. | off-grid/zero OI handled |
| Perp 1m BTC/ETH, premium index 1h | 2020-01.. | |
Disk ≈ 34 GB free. S3 listing is unreachable from the shell; symbol lists come from the archive web
page via the built-in browser.

## 6. Holdout status (2025-01..2026-10)
Spent: hourly momentum/reversal/vol-regime family (HO1–HO4), funding/carry family (HO5).
**Unspent: cross-sectional family (top-50 and long tail)**, microstructure, events.

## 7. Open methodological issues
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

## 9. Ranked priorities
1. **H009-S executability** (E021): funding on shorts, squeeze risk, capacity. Highest exploitation value.
2. If H009-S survives: mechanism discrimination (pump-and-dump vs liquidity vs supply/unlocks) —
   e.g. condition on volume spikes, listing age, perp-vs-spot availability.
3. Long-tail extension of other effects (H003 in tail coins; funding crowding in tail perps) — the
   capital-scarcity theory predicts they survive there.
4. Microstructure (aggTrades) for H003 mechanism; event studies (listings, unlocks).

## 10. Exact next actions
1. When `logs/acq_tail_perps.log` shows completion: build processed perps
   (`build_klines("um", s, "1h")`, `build_funding(s)` for the 374 new symbols).
2. `python -m research.experiments.E021_tail_fade_strategy discovery` (twice, fresh processes).
3. Register H009-S thresholds in REGISTRY.md, commit, run validation once, then holdout once if pass.
