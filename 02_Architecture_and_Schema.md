---
title: "Architecture and Star Schema"
date: 2027-01-01
tags:
  - architecture
  - star-schema
  - recovery-capital
type: architecture
status: active
project: Mind Bender Machine Learning
related:
  - "[[01_Mind_Bender_Overview]]"
  - "[[03_Mathematical_Foundations]]"
created: 2027-01-01
updated: 2027-01-01
---

# Architecture and Star Schema

> [!summary] Design
> Clinical-grade star schema with 1:N temporal depth. Static attributes and archetype profiles live in dimensions; daily observations, recovery capital, transitions, and relapse events live in facts.

## Core States and Event

- **REMISSION** — Sustained non-use / recovery
- **AT_RISK** — Elevated but not imminent risk
- **RELAPSE_RISK** — High probability of return to use
- **RELAPSE** — The discrete event of interest (binomial draw while in RELAPSE_RISK)

## Recovery Capital Integration

Recovery capital is modeled as four domain scores (personal/human, social, physical, cultural) plus a total. These can appear as:
- Slowly varying columns in `fact_observations_mental`, or
- A dedicated `fact_recovery_capital` table linked to encounters.

Domain levels modify archetype hazard multipliers, shock sensitivity, and recovery rates.

## Core Tables

### Dimensions
- **dim_behavioral_archetypes** — Profiles with baseline drive/flexibility plus vulnerability modifiers (hazard_multiplier, shock_sensitivity, recovery_rate, critical_bias).
- **dim_users** — Demographics, baselines, mindfulness/recovery routine flag, archetype_id.
- **dim_concept_dictionary** — Metric definitions and scale bounds (including recovery capital domains).

### Facts
- **fact_encounters_daily** — Daily operational log.
- **fact_observations_mental** — Daily metrics including recovery_balance, domain capital scores, stress, focus, etc.
- **fact_state_transitions** — Sparse Markov rows (previous_state ≠ new_state) with days_in_previous_state.
- **fact_clinical_events** — RELAPSE events plus exogenous life events used for Resilience Delta.

## Integrity Rules

- Primary key uniqueness
- Foreign key integrity
- Population counts match parameters
- Zero pseudo-transitions
- Scale bounds on all continuous scores

## Related Notes

- [[01_Mind_Bender_Overview]]
- [[03_Mathematical_Foundations]]
- [[05_Recovery_Capital_and_Events]]
