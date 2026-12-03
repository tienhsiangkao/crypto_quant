# Prospective Pre-registrations

Scored only on data that did not exist when registered. Code is frozen at the stated commit.
Data source: Binance public archive monthly files, 2026-11 onward.

## P001 — H003 regime sign switch persists (registered 2026-11-29)
* Statistic: `stat_h003` pooled over BTCUSDT/ETHUSDT/ETHBTC, `src/signals/hourly.py`,
  sign-flip null as in `E005_null_calibration.py` (with 95-day warm-up from earlier data).
* Window: 2026-11-01 .. 2027-10-31 (12 months). Score when the 2027-10 monthly files are published.
* Prediction: D > 0. Success: D ≥ 0.016 and one-sided p < 0.10.
  Power note: holdout null sd for 22 months ≈ 0.017 → for 12 months ≈ 0.023. At D = 0.033 the
  expected z ≈ 1.4; power ≈ 0.4. A miss is weak evidence against; a hit is moderate support.
* Interim look allowed once at 6 months, descriptive only (no verdict).

## P002 — H002 multi-scale TSMOM remains positive (registered 2026-11-29)
* Statistic: `stat_h002` pooled, same null, same window as P001.
* Prediction: b > 0. Success: b ≥ 0.035 and p < 0.10. Falsified if b ≤ 0.
  Trend: 0.105 → 0.071 → 0.054; a continued decline to ≤ 0 would end this line of research.

## P003 — Risk-free-aware conditional carry (registered 2026-11-29, conceived after HO5 → prospective only)
* Rule: each Monday, for BTC and ETH separately, hold cash-and-carry if the trailing-28-day funding,
  annualized, exceeds (3-month T-bill yield + 2%); otherwise hold T-bills. Costs as C001-S.
* Window: 2026-11-01 .. 2027-10-31. Benchmark: T-bills only, and C001-S always-on.
* Prediction: rule return ≥ max(T-bill, always-on carry) − 0.5%. This tests whether funding
  spikes are predictable enough (persistence of funding) to time the premium.
* Requires: T-bill series (not yet acquired; FRED DTB3 is public).

## P004 — First-shortability decline continues (registered 2026-11-29; holdout spent for the family)
* Events: E024 FIRST rules on Binance ∪ Bybit (Bybit dates re-scraped from public.bybit.com at scoring
  time), day 0 from 2026-11-01. Statistic: mean CAR_mkt[+1,+30] (all FIRST) and PLACEBO mean.
* Prediction: FIRST mean < 0 and PLACEBO mean > FIRST mean. Score when ≥ 20 FIRST events have
  matured (expected 2027–2028 given the current listing rate). No trading rule is attached (E025).

## P005 — Regime-gated X-sectional momentum and tail funding (H021) (registered 2026-11-30)
* Trigger: the first period after 2026-11-01 in which LEV ≥ 15%/yr (E034 regime) accumulates ≥ 60 ON days.
* Score E018-gated and E009-tail-gated (frozen code at commit 6dfa2d6) over the data through the end of
  that episode + 30 days. Success: base net SR ≥ 0.5 and pessimistic ≥ 0 over ON days; falsified if ≤ 0.
* Also log LEV monthly so the regime state is visible even while dormant.

## P006 — Unlock-window short (registered 2026-11-30; unlock-family holdout spent)
* Each month, re-fetch DeFiLlama emission schedules; events = H024 rules (cliff ≥ 2% of unlocked supply, coin on
  Binance ≥ 60d). Paper trade: short the coin vs the equal-weight top-200 basket from the 00:00 UTC close of d0−5
  to the close of d0+5, equal small size per event, costs 15 bp/side, actual funding where a perp is used.
* Score after ≥ 100 matured events: success if mean net > 0 and median > 0 with hit rate ≥ 55%; report worst
  event and top-5 share. Historical (three periods): mean +0.7–1.5%, median +2.2–2.9%, hit 61–63%, worst −62% to
  −102%, top-5 share 62–98% (descriptive).
* Operational note (2026-12-01, no criteria changed): implemented in `scripts/unlock_paper.py`. Snapshot refresh
  on the first daily run of each calendar month; an event is traded only if d0−5 is after the snapshot date.
  "Close of d" is read in the xs_panel convention (00:00 UTC price at d), so the trade earns 10 daily returns —
  the tested CAR[−5,+5] included one more day before entry. Funding: summed actual rates on the same-coin perp if
  listed at entry, else 0 (spot short).
* Sizing note (H070, 2026-12-01, validation depth; scoring unchanged): median perp bid depth within 1% at entry $698k; impact
  ≈ 25 bp round trip at $100k per event, 57 bp at $250k (frozen capacity definition: $100k per event).

## P007 — New-listing perp short (registered 2026-12-01; new-listing family holdout spent)
* Events: every new Binance spot USDT listing (symbol first trading on/after 2026-12-01, detected daily from the
  public market-data mirror's exchange info) that has a Binance USDⓈ-M perp (same ticker or 1000-prefixed) with a
  published kline on the day before entry. Entry 00:00 UTC on d0+2 (d0 = first spot trading day), exit 00:00 UTC
  on d0+62. Paper trade: short the perp, long the equal-weight top-200 basket (daily rebalanced), equal small size
  per event; net = market simple return − coin simple return − 2 × 15 bp + actual funding received.
* Score after ≥ 100 closed events: success if mean net > 0, median net > 0 and hit rate ≥ 55%; report worst event,
  top-5 share and total funding paid. Historical (holdout, n 106): mean +11.6%, median +21.8%, hit 73%, worst −225%;
  validation (n 61): mean +2.7%, median +27.4%, hit 75%, worst −396% (descriptive).
* Sizing note (H059, 2026-12-01, validation depth data; scoring rule unchanged): median bid depth within 1% at entry $321k;
  market impact ≈ 34 bp round trip at $100k per event, 84 bp at $250k (frozen capacity definition: $250k per event).

## P008 — Coin-age book (registered 2026-12-01; age-factor holdout spent)
* Monthly at 00:00 UTC on the first day of each month from 2026-12: top-200 universe (equal-weight top-200 basket
  rules), age = days since the first Binance spot kline. Paper book: long the oldest quintile, short the youngest
  quintile, equal weight within legs; next-month simple returns, 15 bp per side on turnover; funding ignored for
  the paper score (reported separately where perps exist).
* Score after 18 months: success if the mean monthly net spread > 0 with t ≥ 1.65; report Sharpe, worst month,
  and the share of youngest-quintile coins that have a perp. Historical (FM slope / quintile, descriptive):
  2019–22 +6.2% / +4.0%, 2023–24 +3.9% / +3.1%, 2025–26 +7.7% / +6.9% per month.

## P009 — Liquid coin-age book (top-50) (registered 2026-12-01)
* As P008 but the universe is the top-50 by 30-day volume within the top-200 basket universe (≈ 10 coins per leg).
* Score after 18 months: mean monthly net spread > 0 with t ≥ 1.65. Historical (H041d quintile, descriptive):
  +7.2%/month 2019–22, +6.8%/month 2023–24.

## P010 — Low-minus-high IVOL book (registered 2026-12-01; IVOL holdout spent)
* Monthly at 00:00 UTC on the first day of each month from 2026-12: top-200 basket universe; IVOL = std of residuals of
  daily log returns on the equal-weight market over the previous 30 days (≥ 20 days). Paper book: long the lowest
  IVOL quintile, short the highest, equal weight; next-month simple returns; 15 bp per side on turnover.
* Score after 18 months: mean monthly net spread > 0 with t ≥ 1.65. Historical (descriptive): +4.3% and +4.9%/month net
  in 2019–22 and 2023–24.

## P011 — Short 30-day BTC variance, net of option costs (registered 2026-12-01; BVOL-family holdout spent)
* From H054 (premium positive in validation and holdout, significant only in validation) and H062 (costs ≈ 1.6 vol points).
* Monthly on the first day of each month from 2026-12 at 00:00 UTC: payoff per unit vega-notional =
  (BVOL_d/100)² − (365/30) Σ_{i=1..30} r²_{d+i} (E072 definitions, BTCUSDT daily log returns) minus a cost of
  2 × (BVOL_d/100) × 0.0163 (1.63 vol points converted to variance units). Scored from public archive data only; no options are traded.
* Score after 24 monthly observations (from 2028-12): success if the mean net payoff > 0 with t ≥ 1.65 (non-overlapping months);
  report the worst month, share positive and the payoff in volatility points. Historical (month starts): validation mean
  +0.069 gross (Sharpe 1.92), holdout +0.030 gross (Sharpe 0.74, worst −0.419).

## P012 — Short 30-day ETH variance, net of option costs (registered 2026-12-01, from H063; BVOL-family holdout spent)
* As P011 with ETHBVOLUSDT and ETHUSDT daily log returns; cost 2 × (ETHBVOL_d/100) × 0.0163 (BTC option-cost estimate from
  H062 applied to ETH; ETH option spreads were not measured).
* Score after 24 monthly observations: mean net payoff > 0 with t ≥ 1.65; report worst month and payoff in vol points.
  Historical (validation, month starts): gross mean 0.054, Sharpe 1.03, worst −0.451.

## P013 — BTC-hedged perp short after hourly pump events (registered 2026-12-02, from H078/H078-S; H078 holdout spent)
* From H078 (pump reversal replicated in discovery, validation and holdout: CAR −8.0%, −8.2%, −11.4%) and H078-S (real perp short
  +2.38%/trade in validation, monthly t 1.89 — below its gate, so the money question is open).
* Rules: exactly E095 (event definition, 72-hour spacing, ≥ 30 days of history, perp listed before the event hour) and E096
  (short the perp at the perp close of bar h+1, cover at the close of bar h+73, long BTC spot hedge, funding received/paid,
  50 bp round trip). Events with event hour from 2026-11-01 00:00 UTC to 2027-10-31 inclusive (12 months), built from the
  public archive (spot 1h, USD-M 1h, funding) into `data/prospective/`; the E095/E096 code at commit of this registration is
  reused with only the data roots and window extended. No trades are placed.
* Score once, after 2027-11-04 (last window closed): success if the per-trade mean > 0 and the NW t (2 lags) of the 12 monthly
  mean P&Ls ≥ 1.65. Report: trades, median, hit, worst, losses > 50%, top-5 share, funding per trade, mean with losses capped
  at −100%. Historical: validation +2.38%/trade (monthly t 1.89), worst −145.8%.
* Sizing note (design, not scored): one-off losses beyond −100% of notional occur (≈ 3% of trades lost > 50% in 2023–24);
  any live use would need a per-name cap and a hard stop, which this score does not model.

## P014 — Idiosyncratic crash continuation (registered 2026-12-02, after the H079b holdout failure; holdout spent)
* The H079b holdout failed because one market-wide cascade (2025-10-10, 290 events) rebounded; the remaining events continued
  down (−7.5%). That split was seen in the holdout, so it can only be tested on new data.
* Rules: E097 events (r < −0.15, volume > 10× median, 72-hour spacing, ≥ 30 days of history) **excluding** event hours in which
  (a) BTC's hourly log return < −0.03, or (b) 5 or more symbols meet the event condition in the same hour (counted before the
  72-hour spacing rule). Event hours 2026-11-01 .. 2027-10-31, from public archive data in `data/prospective/`.
* Score once after 2027-11-04: **statistical** — event-mean CAR h+2..h+73 < 0 **and** daily-mean NW t ≤ −1.65;
  **economic** — the E096 perp short on the same events: per-trade mean > 0 and monthly NW t ≥ 1.65. Report both weightings,
  worst trade, funding, losses > 50%. Historical (not a test): validation −9.15% / +3.55% per trade; holdout ex-cluster −7.5%.

## P015 — Coins fade after their first Coinbase trading day (registered 2026-12-03, from H096; holdout spent)
* H096 had the same sign in discovery, validation and holdout (CAR +1..+30 −10.6%, −25.3%, −13.9%) but failed the holdout t bar.
* Rules: E109 unchanged (Coinbase Exchange first daily candle for USD products; Binance USDT spot history ≥ 60 days before; CAR vs
  BTC over days +1..+30). Listing days from 2026-11-01; dates and prices from public data (Coinbase via the browser).
* Score after ≥ 30 events: success if event-mean CAR < 0 and NW t (5) of event-day means ≤ −1.65; report the perp-short economics
  (BTC-hedged, funding, 30 bp) and the +1..+5 window descriptively. No trades are placed.

## P016 — Five-day giveback after an Upbit KRW listing, and its perp short (registered 2026-12-03, from H099b; holdout spent)
* H099b replicated: days +1..+5 vs BTC −8.6% (2018–22, post-hoc), −6.6% (2023–24, t −3.4), −10.9% (2025–26, t −7.2); 5-day BTC-hedged
  perp short +2.9%, +4.9%, +5.6% per trade, worst −37%, −36%, −20%.
* Rules: E112 unchanged (Upbit KRW first daily candle; base on Binance USDT spot ≥ 60 days; entry at the UTC close of the listing day,
  exit at the close of day 5). Listing days from 2026-11-01; Upbit dates collected through the browser.
* Score after ≥ 30 events: statistical success if mean CAR +1..+5 < 0 and NW t (5) ≤ −1.65; **economic** success if the 5-day perp
  short (BTC-hedged, actual funding, 30 bp) has mean > 0 with t ≥ 1.65 and no single trade below −50%. No trades are placed.
* P016 sizing (H105, 2026-12-03): $250k per event keeps round-trip impact ≈ 50 bp (validation depth); scoring unchanged.

## P017 — Upbit giveback with entry one hour after the KRW market opens (registered 2026-12-03, from H107; runs alongside P016)
* H107 (2018–24, 36 events): after the first Upbit KRW trading hour the coin already falls −3.2% vs BTC by the UTC close (t −3.2);
  entry at L+1h through day 5: −10.8% vs −7.6% for P016's daily-close entry.
* Rules: L = first 60-minute KRW candle on Upbit; short the Binance perp at the close of hour L+1 (UTC), BTC-hedged, cover at the
  close of day 5 (24:00 UTC of day 0 + 5 days); 30 bp round trip plus funding; listings from 2026-11-01; ≤ $250k per event (H105).
* Score after ≥ 30 events: statistical success if mean CAR (L+1 → day 5) < 0 with t ≤ −1.65; economic success if the perp short's
  mean > 0 with t ≥ 1.65, no trade below −50%, **and** its mean exceeds P016's on the same events. No trades are placed.

## P018 — After an Upbit investment-warning designation the coin keeps falling until the UTC close (registered 2026-12-03, from H108b; validation inconclusive, holdout not read)
* H108 discovery (2019–22, 15 events on 9 days): from one hour after the notice to 24:00 UTC the coin fell −4.2% vs BTC (t −6.6, 80%
  negative); validation 2023–24 had only 3 events. The 2025–26 holdout was deliberately not read.
* Rules: E121 unchanged (initial designation notices from Upbit's announcements API; coin on Binance USDT spot ≥ 60 days; notices
  after 21:00 UTC excluded); notices from 2026-11-01.
* Score after ≥ 20 events: success if mean intraday drift (T+1h → 24:00 UTC) < 0 with NW t (event-day means) ≤ −1.65; report the
  BTC-hedged intraday short (30 bp) descriptively. No trades are placed.

## P019 — Binance delisting announcements: the coin keeps falling after the announcement day (registered 2026-12-03, from H111v; holdout spent)
* H111v: days +1..+5 vs BTC −14.3% (2022, 4 coins), −12.4% (2023–24, t −3.1), −24.1% (2025–26, t −4.3); day-0 close → removal −60 to −72%.
* Rules: E124 unchanged (spot-delisting announcements from Binance's CMS API; coins with a USDT spot series; removal ≥ day 6).
  Announcements from 2026-11-01. Score after ≥ 30 coins: success if mean CAR(+1..+5) < 0 with t ≤ −1.65 (announcement-day means).
  The perp short is reported descriptively (mean, median, worst) — not a success criterion, given the −328% holdout squeeze.

## P020 — Coins keep falling after Binance adds them to the Monitoring Tag (registered 2026-12-03, from H112; validation inconclusive, holdout not read)
* H112 validation (2023–24): days +1..+5 vs BTC −12.2% over 34 coins, every one of the 5 notices negative; the registered t needed more
  than 5 notices. The 2025–26 holdout (21 notices) was deliberately not read.
* Rules: E125 unchanged (inclusion notices from Binance's CMS news catalog; coins with USDT spot ≥ 60 days; coins with a delisting
  notice in [day 0, day 5] excluded). Notices from 2026-11-01. Score after ≥ 8 notices: success if mean CAR(+1..+5) < 0 and a
  notice-level t (mean / s.e. across notices) ≤ −1.65; report the BTC-hedged perp short descriptively. No trades are placed.

## P021 — Tokens of protocols hit by a large hack (≥ $10M) keep falling over the next month (registered 2026-12-03, post-hoc from H115/H115v; holdout not read)
* H115/H115v (days +2..+30 vs BTC): all hacks −3.1% (2018–22, 8 events) and −7.5% (2023–24, t −1.67, failed the −2.0 bar); hacks at
  or above the median size −7.7% (4 events) and −22.2% (8 events), smaller hacks flat to positive. Found after looking, so prospective only.
* Rules: E128 unchanged except the event filter amount ≥ $10M (DefiLlama hacks; token on Binance USDT spot ≥ 60 days; same token
  within 30 days counted once). Hacks from 2026-11-01. Score after ≥ 12 events: success if mean CAR(+2..+30) < 0 with t ≤ −1.65;
  perp short reported descriptively. No trades are placed.

## P022 — The H017 trend filter as crash insurance (registered 2026-12-04; H017 validation was inconclusive, holdout never read)
* H017 (top-50, monthly, vol-scaled long/flat on the mean sign of 30/90/180/365-day returns): 2019–22 Sharpe 0.94 vs 0.74 always-long,
  max drawdown −11% vs −47% (2022: −8% vs −43%); 2023–24 lagged in a bull market (α −5.4%/yr) with a smaller drawdown (−15% vs −22%).
  H110 (2026-12-03) confirmed the simple filter beat a causal EMD trend on the same coins.
* Rules: E031 unchanged (`long_flat` vs `benchmark`), monthly from 2026-12-01, 15 bp per side; computed from public Binance data.
* Score at the first of: (a) 24 months (2028-12-01), or (b) the always-long benchmark's drawdown from its forward-period peak reaching
  −30%, then scored at the following month end. **Success** if the trend book's maximum drawdown is at most half the benchmark's and
  its Sharpe is no more than 0.3 below the benchmark's. Reported either way: annual returns of both. No trades are placed.
