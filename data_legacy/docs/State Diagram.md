```mermaid
stateDiagram-v2
    direction LR

    %% Define the three discrete states based on the thresholds
    state "State 0: Low Severity\n(x < θ_low)" as S0
    state "State 1: Normal Severity\n(θ_low ≤ x ≤ θ_high)" as S1
    state "State 2: High Severity\n(x > θ_high)" as S2

    %% Initialization
    [*] --> S0

    %% Stability Index (Diagonal Elements)
    S0 --> S0 : M_0,0 (Stability)
    S1 --> S1 : M_1,1 (Stability)

    %% Escalation Score Paths (Transitions to State 2)
    %% Note: M_2,2 acts as both stability and the highest escalation risk
    S0 --> S2 : M_0,2 (Escalation Weight: 0.60)
    S1 --> S2 : M_1,2 (Escalation Weight: 0.25)
    S2 --> S2 : M_2,2 (Stability & Escalation Weight: 0.15)

    %% Recovery / De-escalation Paths
    S1 --> S0 : M_1,0 (Recovery)
    S2 --> S1 : M_2,1 (Recovery)
    S2 --> S0 : M_2,0 (Rapid Recovery)

    %% Standard Degradation (Non-Escalation)
    S0 --> S1 : M_0,1 (Degradation)
```

# test version 2

``` mermaid 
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