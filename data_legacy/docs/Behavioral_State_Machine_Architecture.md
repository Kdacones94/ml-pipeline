# Dynamic Behavioral State Machine

This state machine models the fluid, adaptive nature of a patient's psychological state. Rather than relying on a static label, the system continually ingests daily encounters (e.g., `focused_reflection_time`, `stress_level`) to update a hidden **Latent Balance**. 

As new data arrives, the system recalculates the $3 \times 3$ stochastic transition matrix, adapting the state inertia (`days_in_previous_state`) and evaluating the probabilistic hazard of a discrete burnout event.

## State Machine Diagram

```mermaid
stateDiagram-v2
    direction TB
    
    %% Input Stream
    state "Data Ingestion & Matrix Update" as Ingest
    Ingest : Update M_{3x3}
    Ingest : Calculate Latent Balance
    
    %% Clinical States
    state "Stable (State 0)" as Stable
    Stable : Latent Balance >= 60
    Stable : Low Escalation Risk
    
    state "At-Risk (State 1)" as AtRisk
    AtRisk : Latent Balance 40-59
    AtRisk : Intervention Window Active
    AtRisk : Track State Inertia
    
    state "Critical (State 2)" as Critical
    Critical : Latent Balance < 40
    Critical : Escalation > 0.40
    Critical : High Vulnerability
    
    %% Terminal/Stochastic Outcomes
    state "Stochastic Burnout Event" as Burnout
    Burnout : Binomial Hazard Triggered
    
    state "Environmental Shock" as Shock
    Shock : External Friction
    
    [*] --> Ingest
    Ingest --> Stable : Baseline Established
    
    Stable --> AtRisk : Balance Drops / M_{0,1} Transition
    Stable --> Critical : Severe Escalation (Score > 0.40)
    
    AtRisk --> Stable : Stabilization / Recovery
    AtRisk --> Critical : Inertia Decay / M_{1,2} Transition
    
    Critical --> AtRisk : Clinical Intervention
    Critical --> Burnout : p = max(0, (40 - balance)/100)
    
    Shock --> Ingest : Triggers Resilience Delta Check
    Burnout --> [*]
```

## Adaptive Response Mechanisms
1. **Continuous Recalibration:** The state machine does not lock users into a deterministic path. If a user in the `Critical` state registers consecutive high `radical_acceptance_score` inputs, the transition matrix updates the $M_{2,1}$ pathway, forcing a state regression back to `At-Risk`.
2. **State Inertia:** The variable `days_in_previous_state` acts as a temporal weight. The longer a user remains in `At-Risk`, the higher the statistical probability of a shift towards `Critical` or an external trigger manifesting.
3. **Stochastic Emergence:** Being in the `Critical` state does *not* automatically generate a burnout event. The system applies the binomial distribution $np.random.binomial(1, burnout\_risk)$, modeling real-world biological resistance where identical data points can yield different clinical realities.