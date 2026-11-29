# RESEARCH_STATE — authoritative continuity document

Last updated: 2026-11-29 (end of session 1). Append a dated section per session; do not delete
earlier conclusions — mark them superseded.

## 1. Current research questions
1. What explains the volatility-regime dependence of short-horizon autocorrelation (H003), and is
   its high-vol reversal leg driven by forced selling (liquidations) in perps?
2. Is the remaining time-series momentum (H002, decaying 0.105 → 0.071 → 0.054) a durable
   phenomenon or a bull-market artifact, and can a low-turnover form clear costs?
3. Is funding *carry* (not funding-predicted price moves) a stable risk premium, and what are
   its tail/squeeze risks and capacity?
4. Meta-question raised by session 1: most unconditional effects have decayed 2017 → 2026.
   Is *conditional* structure (state-dependent effects) systematically more persistent?

## 2. Phase
Phase I (atlas) done for BTC/ETH/ETHBTC. Phase II (conditional expectancy) started on hourly
data. Phase III families touched: momentum/reversal, volatility regimes, funding (cross-section).
Not yet touched: cross-sectional spot momentum/residuals, microstructure (trades/books), OI,
liquidations, basis/term structure, cross-exchange.

## 3. Established findings (details: `research/findings/FINDINGS.md`)
| ID | Finding | Class |
|----|---------|-------|
| F001 | Heavy tails (Hill α≈2.7–3.7), H≈0.48, long-memory vol, pooled-ACF artifacts, BTC→ETH 1m lead-lag decayed 0.085→0.018 | Descriptive |
| F004 / H003 | Short-horizon (1–4h) slopes: continuation in calm regimes, reversal in turbulent ones. D = 0.048 / 0.033 / 0.033 across discovery / validation / holdout (p 0.03 each, out of sample) | **REPLICATED** (validation + holdout) |
| F004 (E010) | High-vol reversal follows down-moves only; calmest-decile continuation is the largest piece | EXPLORATORY |
| F003 / H002 | Multi-scale TSMOM (stat.) positive but decaying; holdout p = 0.075 | INCONCLUSIVE (holdout) |

## 4. Rejected / failed
| ID | What | Why |
|----|------|-----|
| H001 | 24-hour echo reversal | Replicated 2023–24, **gone in 2025–26** (ρ24 = +0.005) |
| H002-S1 | Vol-targeted TSMOM perp strategy | Net SR 1.07 → 1.09 → **−0.22** in holdout; long leg did all the work; costs > gross in range-bound market |
| H004 | Cross-sectional funding crowding reversal | Strong 2020–21, zero 2022, **zero in validation** (t −0.13) |
| H004-S1 | Funding cross-section book | Net SR 1.79 → −0.53; only funding carry remains, less than costs at 113× turnover |

## 5. Active experiments
None running. Prospective pre-registrations P001 (H003) and P002 (H002) await data
2026-11..2027-10 (`research/registry/PROSPECTIVE.md`).

## 6. Dataset inventory (Binance public archive, SHA256-verified, `data/manifests/downloads.jsonl`)
| Dataset | Coverage | Location |
|---------|----------|----------|
| Spot 1m klines BTCUSDT, ETHUSDT, ETHBTC | 2017-08 .. 2026-10 | `data/processed/spot_*_1m.parquet` (+ holdout part) |
| Spot 1h klines, 92-symbol candidate universe incl. delisted (LUNA, FTT, XMR, WAVES…) | listing .. 2026-10 | `spot_*_1h.parquet` |
| USD-M perp 1h klines + funding, 87 symbols | 2020-01 .. 2026-10 | `um_*_1h.parquet`, `um_*_funding.parquet` |
| USD-M perp 1m klines BTC/ETH; premium index 1h BTC/ETH | 2020-01 .. 2026-10 | raw only (premium) / `um_*_1m.parquet` |
Raw 1.3 GB, processed 1.2 GB, holdout 0.36 GB. Disk free ≈ 36 GB.
QC: `data/manifests/qc_processed.json`. Known gaps: ~8.5k missing minutes in spot 1m (exchange
outages, left as NaN; hourly bars with < 90% coverage zeroed); Binance switched spot timestamps to
microseconds on 2025-01-01 (handled in `store._to_utc`); some delisted perps have flat tails.
Not yet downloaded: `metrics` (open interest, long/short ratios, 5-min, daily files from ~2021-12),
aggTrades, bookTicker, other exchanges.

## 7. Holdout status
Holdout reads: 9 logged lines (`data/manifests/holdout_access.log`), all for registered single
tests HO1–HO4. **Spent for the hourly momentum / reversal / volatility-regime family** —
confirmation in that family is now prospective only. Unspent for funding/basis, cross-sectional,
microstructure, OI/liquidation families.

## 8. Open methodological issues
* Validation family multiplicity: BH used (protocol); Holm would not reject V1–V3 (adj. p 0.06).
* Permutation/shift nulls at fixed costs test "better than random", not "profitable" — always pair
  with net-vs-zero criteria (adopted in H004-S1).
* The vol estimator is the same across experiments (EWMA hl 72h); sensitivity to this choice not
  yet tested for H003.
* Cost model is a schedule-based assumption (no order-book data yet); slippage for alts uncertain.
* Pooled per-asset statistics are not independent across BTC/ETH (corr ≈ 0.8) — shared-sign
  nulls account for it in the pooled test.

## 9. Known limitations
Single venue (Binance). OHLCV only — no intrabar paths, no queue/fill modeling. Spot shorting
assumed via perps. Funding before 2020 not available in archive. Universe candidate list is a
hand-curated superset (point-in-time membership by volume rank mitigates but does not remove
selection of which coins were ever candidates).

## 10. Ranked research priorities
1. **H003 mechanism, liquidation leg** — download perp `metrics` (OI) for BTC/ETH (+~20 alts);
   test whether high-vol reversal after down-moves concentrates after OI drops (forced
   deleveraging) and whether it is stronger in perp than spot. High information gain; the only
   replicated effect.
2. **Funding carry as a risk premium** — low-turnover (weekly) delta-neutral carry; measure
   squeeze/tail drawdowns, capacity. Holdout unspent for this family.
3. **Cross-sectional spot residual momentum/reversal** in the 92-coin universe (BTC-beta-adjusted),
   point-in-time; family untouched, holdout unspent.
4. **Low-turnover TSMOM (long-biased)** — only as a new prospectively-confirmed hypothesis.
5. **Microstructure** (aggTrades: order-flow imbalance, impact) — after checking size (~GBs/month).

## 11. Exact next actions
1. Download `futures/um/daily/metrics` for BTCUSDT, ETHUSDT (2021-12 → 2026-10; ~1,800 small
   daily files each). Build OI-change features at 5m/1h; restrict analysis to discovery
   (≤ 2022-12, so only ~1 year of OI discovery data — consider redefining a funding/OI-family
   discovery window and document it in PROTOCOL v1.1 before testing).
2. Run E011: high-vol down-move reversal conditional on Δ OI (discovery), spot vs perp.
3. Run E012: weekly funding-carry book on discovery; register before validation.
4. At 2027-05: descriptive interim look for P001/P002; at 2027-11: score them.
