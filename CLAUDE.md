# Crypto Quant Lab — instructions for Claude sessions

Independent research lab for discovering, explaining and falsifying cryptocurrency market
inefficiencies. **Read `RESEARCH_STATE.md` first** — it is the authoritative continuity document.

## Hard rules
* No live trading, no exchange accounts, no API keys. Public data only.
* Never modify projects outside this folder (PioSolver, Poker Lab, Dream Lab, GTO Wizard, personal files).
* Disk is tight (~37 GB free at session 1). Check `df -h /c` before downloads > 2 GB; ask the
  owner before > 10 GB or before deleting data.
* Protocol (`research/PROTOCOL.md`) is frozen. Partitions: DISCOVERY ≤ 2022-12-31,
  VALIDATION 2023–2024, HOLDOUT 2025-01..2026-10 (in `data/holdout/`, reads are logged),
  PROSPECTIVE ≥ 2026-11. Never read the holdout except via `load_holdout`/`load_through_holdout`
  for a registered single final test.
* Register hypotheses in `research/registry/REGISTRY.md` with frozen criteria and **commit before**
  running any validation/holdout test. Log every test in `research/registry/validation_log.md`.
  Never edit criteria after a test. Append; don't rewrite history.

## Environment
* Python: `C:/Users/admin/anaconda3/python.exe` (3.13; numpy 2.4, pandas 2.3, scipy, statsmodels,
  pyarrow, polars, duckdb, matplotlib). numba is broken (numpy 2.4); `arch` not installed.
* Run modules from repo root: `python -m research.experiments.E00x_name [partition]`.
* Tests: `python -m pytest -q tests`.
* Windows default encoding is GBK: always open text files with `encoding="utf-8"`.

## Code map
* `src/data/binance_archive.py` — checksum-verified downloader for data.binance.vision (APIs are geo-blocked; archive works).
* `src/data/store.py` — zips → parquet with holdout split; `load`, `load_holdout`, `load_funding`.
* `src/data/panel.py` — point-in-time daily perp panel (funding, volume, fwd returns).
* `src/statistics/core.py` — NW s.e., block bootstrap, VR test, Hill, ACF (validated in `tests/`).
* `src/signals/hourly.py` — vol-standardized hourly signals + registered statistics H001–H003 + sign-flip null.
* `src/backtesting/hourly_bt.py` — auditable weight-based backtester (1-bar delay, costs, funding).
* `src/statistics/plotstyle.py` — figure palette.

## Evidence classes
EXPLORATORY → INCONCLUSIVE / REJECTED / REPLICATED → ECONOMICALLY VIABLE → PROSPECTIVELY VERIFIED.
Statistical and economic significance are always reported separately. Default null for linear
predictability: wild sign-flip (preserves the volatility path).
