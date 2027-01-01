---
title: "Mathematical Foundations"
date: 2027-01-01
tags:
  - mathematics
  - markov
  - recovery-capital
  - relapse
type: mathematical
status: active
project: Mind Bender Machine Learning
related:
  - "[[01_Mind_Bender_Overview]]"
  - "[[02_Architecture_and_Schema]]"
created: 2027-01-01
updated: 2027-01-01
---

# Mathematical Foundations

> [!summary]
> A recovery_balance functional (modulated by recovery capital) drives a discrete state map. Archetype modifiers scale hazard, transition bias, and shock response. Life events produce a measurable Resilience Delta.

## Recovery Balance

\[
B_t = 100 - |E_t - F_t|
\]

Optionally adjusted by a recovery-capital term:

\[
B_t' = B_t + \alpha \cdot (\text{total\_capital}_t - 50)
\]

where \(E_t\) is effort/focus intensity and \(F_t\) is flexibility/acceptance.

## Discrete State Mapping

\[
S_t =
\begin{cases}
\text{REMISSION} & \text{if } B_t' \ge 60 \\
\text{AT_RISK} & \text{if } 40 \le B_t' < 60 \\
\text{RELAPSE_RISK} & \text{if } B_t' < 40
\end{cases}
\]

Hysteresis bands of half-width \(\delta\) suppress chatter.

## Transition Matrix and Stability

Count matrix \(C\) and Laplace-smoothed stochastic matrix \(M\). Stability index \(I_{\text{stable}} = \frac{1}{K}\operatorname{Tr}(M)\). Escalation score aggregates transitions toward RELAPSE_RISK.

Archetype `critical_bias` is added to the RELAPSE_RISK column before row renormalization.

## Binomial Hazard

While in RELAPSE_RISK:

\[
p_t = \max\left(0, \frac{40 - B_t'}{100}\right) \times \text{hazard\_multiplier}
\]

A RELAPSE event is realized by a Bernoulli draw.

## Resilience Delta

For a life event at \(t_s\):

\[
\Delta_{\text{res}} = B_{t_s^+} - B_{t_s^-}
\]

Immediate impact is scaled by archetype `shock_sensitivity`; recovery follows an exponential decay governed by `recovery_rate`.

## Related Notes

- [[01_Mind_Bender_Overview]]
- [[02_Architecture_and_Schema]]
- [[05_Recovery_Capital_and_Events]]
