# Crypto Quant Lab

First-principles research into cryptocurrency market inefficiencies: what information at time t
changes the distribution of future returns, why, and whether it survives costs.

* `RESEARCH_STATE.md` — current state, findings, priorities, next actions (start here)
* `research/PROTOCOL.md` — sample partitions, inference standards, cost model (frozen)
* `research/registry/` — hypothesis registry, validation/holdout log, prospective pre-registrations
* `research/findings/FINDINGS.md` — knowledge base and synthesis
* `research/experiments/` — experiment scripts (E001–E010) and JSON results
* `figures/` — evidence figures referenced by findings

Reproduce data: `python scripts/acquire_initial.py all` then `python scripts/build_processed.py`
(~1.9 GB raw zips from data.binance.vision, SHA256-verified; provenance in `data/manifests/`).
