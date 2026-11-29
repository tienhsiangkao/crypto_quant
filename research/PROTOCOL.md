# Research Protocol (v1.0, frozen 2026-11-29)

This document is fixed before any hypothesis is tested. Changes require a new version
with a dated changelog entry; old versions are never edited.

## 1. Sample partitions (by calendar time, UTC)

| Partition   | Range                      | Use |
|-------------|----------------------------|-----|
| DISCOVERY   | data start .. 2022-12-31   | Unlimited exploration. All atlas work, surfaces, model building. |
| VALIDATION  | 2023-01-01 .. 2024-12-31   | One confirmatory test per registered hypothesis, with criteria fixed in the registry *before* the test is run. Every test is logged in `research/registry/validation_log.md`. |
| HOLDOUT     | 2025-01-01 .. 2026-10-31   | Physically stored in `data/holdout/`. Touched only for hypotheses that passed validation and economic screens. Every read is logged in `data/manifests/holdout_access.log`. |
| PROSPECTIVE | 2026-11-01 onward          | Not yet in the dataset at protocol freeze. Pre-registered predictions are scored on it as it arrives. |

Purge/embargo: any feature or target window that straddles a partition boundary is dropped
(embargo = max(lookback, horizon) on each side).

Contamination rule: if the holdout is used for anything other than a single final test of
a registered hypothesis, it is reclassified as VALIDATION-2 and a new evaluation protocol
(prospective only) becomes the sole confirmatory source.

## 2. Inference standards

* Overlapping horizons: Newey–West with lag ≥ 2·h (in bars) **and** circular block bootstrap
  with block ≥ max(2h, 1 day). Report both; act on the weaker.
* Report effective sample size ≈ N/h for overlapping targets; for daily or slower effects also
  report the number of independent calendar periods.
* Multiple testing: all validation tests in the log form one family. Report Holm-adjusted and
  Benjamini–Hochberg q-values across the family. Discovery-phase search breadth (number of
  cells/specifications examined) is recorded with each finding.
* A finding is REPLICATED only if: (a) same sign in validation, (b) validation effect ≥ 1/3 of
  discovery effect, (c) validation one-sided p < 0.05 after dependence correction and survives
  BH at q = 0.10 across the validation family, (d) holds in ≥ 2 of the 3 core assets or in the
  cross-section, unless the hypothesis is asset-specific by construction.

## 3. Cost model (base assumptions; sensitivity always reported)

Binance VIP0 schedule as reference. Per side, in basis points of notional:

| Scenario    | Spot BTC/ETH | Perp BTC/ETH | Alts (spot or perp) |
|-------------|-------------:|-------------:|--------------------:|
| Optimistic  | 4            | 3            | 8                   |
| Base        | 8            | 5.5          | 15                  |
| Pessimistic | 12           | 8            | 30                  |

Taker execution at next bar open is the default. Maker fills are never assumed from OHLCV.
Round trip = 2 × per-side. Funding is charged at actual historical rates for perp positions.

## 4. Evidential classes

EXPLORATORY → INCONCLUSIVE / REJECTED / REPLICATED → ECONOMICALLY VIABLE → PROSPECTIVELY VERIFIED,
as defined in `CLAUDE.md`. Statistical and economic significance are always reported separately.
