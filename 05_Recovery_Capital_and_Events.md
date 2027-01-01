---
title: "Recovery Capital and Life Events Framework"
date: 2027-01-01
tags:
  - recovery-capital
  - life-events
  - archetypes
  - resilience-delta
type: framework
status: active
project: Mind Bender Machine Learning
related:
  - "[[01_Mind_Bender_Overview]]"
  - "[[03_Mathematical_Foundations]]"
  - "[[04_Implementation_Roadmap]]"
created: 2027-01-01
updated: 2027-01-01
---

# Recovery Capital and Life Events Framework

> [!summary]
> Recovery capital supplies the multi-domain resource stock that modulates baseline vulnerability, shock response, and recovery speed. Life events produce measurable Resilience Delta whose magnitude depends on archetype-specific sensitivity and recovery rate.

## Recovery Capital Domains

Standard taxonomy used in the literature (ARC, BARC-10, MIRC):

| Domain | Examples | Role in calculations |
|--------|----------|----------------------|
| Personal / Human | Skills, self-efficacy, hope, mental/physical health, coping | Raises recovery_balance; lowers hazard multiplier |
| Social | Supportive networks, recovery peers, family support | Buffers shock sensitivity; speeds recovery |
| Physical | Housing, financial stability, employment, access to care | Reduces immediate impact of material shocks |
| Cultural / Community | Recovery identity, values, access to recovery-supportive community | Sustains long-term remission probability |

Instruments: ARC (50 items, 10 subscales), BARC-10 (brief), MIRC (28 items, four factors).

## Archetype Modifiers

Each archetype profile carries:

- `hazard_multiplier` — scales daily relapse probability while in RELAPSE_RISK
- `shock_sensitivity` — scales immediate balance drop after a life event
- `recovery_rate` — governs exponential return toward baseline after a shock
- `critical_bias` — additive shift toward RELAPSE_RISK column of the transition matrix (renormalized)

## Life Events

Sparse exogenous shocks (JOB_LOSS, BEREAVEMENT, FINANCIAL_SHOCK, DIVORCE_SEPARATION, MAJOR_RELOCATION).

Immediate impact = base_impact × shock_sensitivity.  
Subsequent recovery = impact × exp(–recovery_rate × days_since).  
Resilience Delta = post_balance – pre_balance.

## Implementation

See `archetype_event_framework.py` for the dataclass profiles, shock function, biased transition matrix, and adjusted hazard. These can be imported by either generator.

## Related Notes

- [[01_Mind_Bender_Overview]]
- [[03_Mathematical_Foundations]]
- [[04_Implementation_Roadmap]]
