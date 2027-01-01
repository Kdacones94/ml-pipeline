---
title: "Mind Bender Machine Learning — Project Overview"
date: 2027-01-01
tags:
  - project/overview
  - substance-use
  - recovery-capital
  - relapse
  - state-machines
aliases:
  - Project Overview
type: project-overview
status: active
project: Mind Bender Machine Learning
area: Personal Research / Substance Use Recovery Modeling
created: 2027-01-01
updated: 2027-01-01
---

# Mind Bender Machine Learning — Project Overview

> [!summary] Core Idea
> Model substance-use relapse risk as a **stochastic emergent process** over longitudinal trajectories. Daily observations of recovery-related metrics, modulated by recovery capital and archetype-specific vulnerability, drive a three-state machine (REMISSION / AT_RISK / RELAPSE_RISK). Relapse events are drawn probabilistically only while in RELAPSE_RISK.

## What This Project Is

A personal research pipeline that reframes recovery stability as occupancy of a dynamic state space. Continuous daily metrics (and multi-domain recovery capital) generate a recovery_balance score. This score maps into states with hysteresis. Relapse is a binomial hazard conditioned on the current state and the individual’s archetype modifiers, reflecting real biological and social noise.

The work incorporates recovery capital (personal, social, physical, cultural) as a slowly varying resource stock that influences baseline vulnerability, shock response, and recovery speed.

## Key Design Principles

- **Longitudinal depth** — 1,000 users × 90 daily encounters (other windows supported for design comparison).
- **Recovery capital** — Multi-domain resource measures that modify risk and resilience.
- **Stochastic emergence** — Relapse is a binomial hazard, not a hard threshold.
- **Archetype-conditioned vulnerability** — Profiles carry hazard multipliers, shock sensitivity, and recovery rates.
- **Explicit rates** — Numerators (relapses) and denominators (person-time or days-in-state) stay visible.
- **Integrity first** — Primary/foreign key checks and zero pseudo-transitions.

## Primary Objectives

1. Produce a reproducible generator (continuous-first or Markov-driven) that satisfies the stochastic and longitudinal claims.
2. Enable Markov transition analysis with state inertia.
3. Support survival / time-to-event analysis and Resilience Delta under life-event shocks.
4. Incorporate recovery capital domains into balance, hazard, and recovery calculations.
5. Compute interpretable rate metrics stratified by archetype and capital level.

## Related Notes

- [[02_Architecture_and_Schema]]
- [[03_Mathematical_Foundations]]
- [[04_Implementation_Roadmap]]
- [[05_Recovery_Capital_and_Events]]
