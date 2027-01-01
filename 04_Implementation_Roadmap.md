---
title: "Implementation Roadmap and Next Steps"
date: 2027-01-01
tags:
  - roadmap
  - implementation
type: roadmap
status: active
project: Mind Bender Machine Learning
related:
  - "[[01_Mind_Bender_Overview]]"
  - "[[05_Recovery_Capital_and_Events]]"
created: 2027-01-01
updated: 2027-01-01
---

# Implementation Roadmap and Next Steps

> [!summary]
> Core generators (continuous-first and Markov-driven) and the archetype/event framework exist. Highest-leverage remaining work is full integration of recovery-capital domains into daily generation and hazard calculation, followed by stratified rate metrics.

## Phases

### Phase 1 — Data Seeding
- Continuous-first generator (`behavioral_generator.py`) or Markov-driven generator (`markov_driven_generator.py`).
- Archetype profiles with vulnerability modifiers (`archetype_event_framework.py`).
- Life-event injection and Resilience Delta.
- Target: 1,000 users × 90 days, fixed seed, integrity checks.

### Phase 2 — Integrity Validation
- Population counts, PK/FK, zero pseudo-transitions, scale bounds.

### Phase 3 — Recovery Capital Integration
- Add four domain scores + total to observations.
- Make recovery_balance, hazard, and recovery rate depend on capital stock.
- Optionally emit BARC-10-style items in a flow table.

### Phase 4 — Modeling
- Empirical transition matrices and stability indices by archetype and capital level.
- Relapse events per 100 person-days in RELAPSE_RISK.
- Resilience Delta summaries under controlled shocks.
- Survival / time-to-event from RELAPSE_RISK entry.

## Immediate Next Actions

- [ ] Wire recovery-capital domains into the daily generator loop
- [ ] Run full 1,000 × 90 generation and confirm integrity
- [ ] Produce one stratified rate metric
- [ ] Document generation process for auditability

## Related Notes

- [[01_Mind_Bender_Overview]]
- [[05_Recovery_Capital_and_Events]]
