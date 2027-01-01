# Clinical Machine Learning Pipeline: Topological & Mathematical Diagrams

This document formalizes the architecture of the **Stochastic Behavioral Modeling Pipeline** using Mermaid diagrams mapped directly to the mathematical definitions of its states, sets, matrices, vectors, functions, and transformations.

---

## 1. Global System Topology (Coupled State-Operator Framework)

Following the variational principle where the **adaptive multiresolution state generates its own intrinsic operator**, the clinical pipeline treats patient observations as an evolving state $\mathfrak{S}_t$ that dynamically determines the stochastic transition matrix $\mathbf{M}_t$, hazard rate $p_t$, and downstream prediction $\hat{y}$.

```mermaid
flowchart TD
    %% Global Inputs
    subgraph Raw_Observations["Continuous Observation Set X ⊂ ℝ²"]
        E["Effort Intensity: E_t"]
        F["Cognitive Flexibility: F_t"]
    end

    subgraph Latent_Transformation["Latent Balance Function B_t"]
        B["B_t = 100 - |E_t - F_t|"]
    end

    subgraph Discrete_State_Space["Discrete State Partitioning S_t ∈ {0, 1, 2}"]
        S0["State 0: Stable (B_t ≥ 60)"]
        S1["State 1: At-Risk (40 ≤ B_t < 60)"]
        S2["State 2: Critical (B_t < 40)"]
    end

    subgraph Stochastic_Operator["Intrinsic Operator Generation"]
        C["Transition Count Matrix C ∈ ℝ³ˣ³"]
        M["Smoothed Stochastic Matrix M ∈ ℝ³ˣ³"]
    end

    subgraph Vector_Space["Feature Vector Space Z ⊂ ℝ⁹⁺ᵈ"]
        VEC["vec(M) ∈ ℝ⁹"]
        DEM["Demographics Vector d ∈ ℝᵈ"]
        Z["Concatenated Feature Vector z = [vec(M)ᵀ, dᵀ]ᵀ"]
    end

    subgraph Functional_Inference["Downstream Risk & Survival Mechanics"]
        HAZ["Hazard Probability p_t = max(0, (40 - B_t)/100)"]
        CUM["Cumulative Hazard H(t) = ∑ -ln(1 - p_k)"]
        LOG["Risk Probability ŷ = σ(wᵀz + b)"]
    end

    %% Flow Connections
    E & F --> B
    B -->|S_t Mapping| Discrete_State_Space
    Discrete_State_Space -->|Sequence S| C
    C -->|Laplace Smoothing| M
    M -->|Flatten| VEC
    VEC & DEM --> Z
    Z --> LOG
    S2 --> HAZ
    HAZ --> CUM
```

---

## 2. Sets & Partition Space Topology

Mathematics of the observation space $\mathbb{X} = [0, 100]$, partitioned into three disjoint subsets forming a total coverage of the clinical domain.

*   **Continuous Domain Set:** $\mathbb{X} = [0, 100] \subset \mathbb{R}$
*   **Subsets:** $I_0 = [60, 100]$, $I_1 = [40, 60)$, $I_2 = [0, 40)$
*   **Properties:** $I_0 \cup I_1 \cup I_2 = \mathbb{X}$ and $I_i \cap I_j = \emptyset, \forall i \ne j$

```mermaid
graph LR
    subgraph Domain["Observation Domain X = [0, 100]"]
        direction TB
        subgraph I0["Subset I₀ = [60, 100]"]
            x0["x_t ∈ [60, 100]"]
        end
        subgraph I1["Subset I₁ = [40, 60)"]
            x1["x_t ∈ [40, 60)"]
        end
        subgraph I2["Subset I₂ = [0, 40)"]
            x2["x_t ∈ [0, 40)"]
        end
    end

    subgraph Codomain["Discrete State Codomain S ∈ {0, 1, 2}"]
        s0["State 0: Stable"]
        s1["State 1: At-Risk"]
        s2["State 2: Critical"]
    end

    I0 -->|Surjective Map S_t| s0
    I1 -->|Surjective Map S_t| s1
    I2 -->|Surjective Map S_t| s2
```

---

## 3. Dynamic Behavioral State Machine Topology

State transitions governed by the stochastic matrix elements $M_{i,j} = \mathbb{P}(S_{t+1} = j \mid S_t = i)$, state inertia weights, and non-deterministic emergence.

```mermaid
stateDiagram-v2
    direction TB

    state "State 0: Stable (B_t ≥ 60)" as S0
    state "State 1: At-Risk (40 ≤ B_t < 60)" as S1
    state "State 2: Critical (B_t < 40)" as S2

    state "Stochastic Emergence" as Event {
        [*] --> BinomialHazard : p_t = max(0, (40 - B_t)/100)
        BinomialHazard --> BurnoutEvent : Draw = 1
        BinomialHazard --> Resilient : Draw = 0
    }

    state "Exogenous Shock" as Shock {
        [*] --> EnvironmentalShock : Impact Δ_shock
        EnvironmentalShock --> DampeningCheck : Evaluated via I_stable
    }

    [*] --> S0 : Baseline Ingestion

    S0 --> S0 : M₀,₀ (Persistence)
    S0 --> S1 : M₀,₁ (Decline)
    S0 --> S2 : M₀,₂ (Escalation Score R > 0.40)

    S1 --> S0 : M₁,₀ (Recovery)
    S1 --> S1 : M₁,₁ (Inertia: days_in_previous_state)
    S1 --> S2 : M₁,₂ (Deterioration)

    S2 --> S1 : M₂,₁ (Intervention / Radical Acceptance)
    S2 --> S2 : M₂,₂ (Critical Inertia)
    S2 --> Event : Triggers Binomial Hazard

    Shock --> S0 : Δ_res ≈ 0 (High Stability Dampening)
    Shock --> S2 : Δ_res > 0 (Low Stability Shift)
```

---

## 4. Matrix Architecture & Transformation Pipeline

Transformation of discrete trajectory logs $\mathbf{S}$ into empirical transition counts $\mathbf{C} \in \mathbb{R}^{3 \times 3}$, smoothed stochastic matrix $\mathbf{M} \in \mathbb{R}^{3 \times 3}$, and dual trace/escalation scalar projections.

```mermaid
flowchart LR
    subgraph Log_Sequence["State Sequence S"]
        SEQ["(S₁, S₂, ..., S_N)"]
    end

    subgraph Transition_Count["Count Matrix C ∈ ℝ³ˣ³"]
        C_mat["C_ij = ∑ 𝕀(S_k = i ∧ S_k+1 = j)"]
    end

    subgraph Smoothing_Transformation["Laplace Normalization Map"]
        SMOOTH["M_ij = (C_ij + ε) / ∑_k (C_ik + ε)"]
    end

    subgraph Stochastic_Matrix["Right-Stochastic Matrix M ∈ ℝ³ˣ³"]
        M_mat["[ M₀,₀  M₀,₁  M₀,₂ ]
 [ M₁,₀  M₁,₁  M₁,₂ ]
 [ M₂,₀  M₂,₁  M₂,₂ ]"]
    end

    subgraph Matrix_Projections["Scalar Derived Metrics"]
        TRACE["Stability Index: I_stable = ⅓ Tr(M)"]
        ESC["Escalation Score: R = wᵀ M_:,2
where w = [0.6, 0.25, 0.15]ᵀ"]
    end

    SEQ --> C_mat
    C_mat --> SMOOTH
    SMOOTH --> M_mat
    M_mat --> TRACE
    M_mat --> ESC
```

---

## 5. Vector Space Mappings & Concatenation Flow

Vector transformations mapping the matrix space $\mathbb{R}^{3 \times 3}$ to the flattened vector space $\mathbb{R}^9$, concatenating demographic vectors $\mathbf{d} \in \mathbb{R}^d$, and projecting through logistic hyperplanes.

```mermaid
flowchart TD
    subgraph Matrix_Space["Matrix Space M ∈ ℝ³ˣ³"]
        M_tensor["Matrix M"]
    end

    subgraph Vectorization["Vectorization Operator vec(·)"]
        VEC_OP["vec(M) = [M₀,₀, M₀,₁, M₀,₂, M₁,₀, M₁,₁, M₁,₂, M₂,₀, M₂,₁, M₂,₂]ᵀ ∈ ℝ⁹"]
    end

    subgraph Demographic_Space["Covariate Space d ∈ ℝᵈ"]
        DEMO["d = [Age, Baseline_Discipline, Baseline_Flexibility, ...]ᵀ"]
    end

    subgraph Tensor_Concatenation["Concatenation Operator ⊕"]
        Z_VEC["z = [vec(M)ᵀ, dᵀ]ᵀ ∈ ℝ⁹⁺ᵈ"]
    end

    subgraph Linear_Projection["Affine Transformation"]
        DOT["Inner Product: η = wᵀz + b"]
    end

    subgraph NonLinear_Activation["Sigmoidal Mapping σ(·)"]
        SIG["ŷ = 1 / (1 + e⁻ⁿ) ∈ [0, 1]"]
    end

    M_tensor --> VEC_OP
    VEC_OP & DEMO --> Z_VEC
    Z_VEC --> DOT
    DOT --> SIG
```

---

## 6. Functional & Survival Analysis Transformations

Mathematical bridge mapping discrete observation features to discrete hazard probabilities $p_t$, cumulative hazard integrals $H(t)$, and continuous survival functions $S(t)$.

```mermaid
flowchart LR
    subgraph Observation_Inputs["Raw Metrics"]
        E["Effort Intensity (E_t)"]
        F["Cognitive Flexibility (F_t)"]
    end

    subgraph Functional_1["Latent Balance Functional B_t"]
        B["B_t = 100 - |E_t - F_t|"]
    end

    subgraph Functional_2["Discrete Hazard Function p_t"]
        P["p_t = max(0, (40 - B_t) / 100)"]
    end

    subgraph Functional_3["Logarithmic Survival Transform"]
        LOG_T["-ln(1 - p_k)"]
    end

    subgraph Functional_4["Cumulative Hazard Integrator H(t)"]
        H["H(t) = ∑_k=0ᵀ -ln(1 - p_k) ≈ ∑_k=0ᵀ p_k"]
    end

    subgraph Functional_5["Continuous Survival Function S(t)"]
        S["S(t) = exp(-H(t)) = ∏_k=0ᵀ (1 - p_k)"]
    end

    E & F --> B
    B --> P
    P --> LOG_T
    LOG_T --> H
    H --> S
```

---

## 7. Resilience Shock Dampening & Causal Inference Operator

Topological representation of the **Resilience Delta Operator** $\Delta_{res}$ evaluating causal resistance to environmental shocks $t_s$ as a function of the matrix stability trace $I_{stable}$.

```mermaid
flowchart TD
    subgraph Input_Trajectory["Longitudinal Latent Balance Trajectory B_t"]
        PRE["Pre-Shock Limit: lim_(t → t_s⁻) B_t"]
        SHOCK["Exogenous Shock Event at time t_s"]
        POST["Post-Shock Limit: lim_(t → t_s⁺) B_t"]
    end

    subgraph Causal_Operator["Resilience Delta Operator Δ_res"]
        DELTA["Δ_res = lim_(t → t_s⁺) B_t - lim_(t → t_s⁻) B_t"]
    end

    subgraph Stability_Condition["Matrix Trace Inertia"]
        TRACE_COND["I_stable = ⅓ Tr(M)"]
    end

    subgraph Limit_Analysis["Asymptotic Dampening Mechanism"]
        CASE1["If I_stable → 1 ⇒ M → I₃ (Identity Matrix)
State Inertia holds: S_(t_s⁺) = S_(t_s⁻)
Result: Δ_res → 0 (Shock Dampened)"]
        CASE2["If I_stable ≪ 1 ⇒ Off-diagonal transitions active
State Shift: S_(t_s⁺) = 2
Result: Δ_res = Δ_shock (High Vulnerability)"]
    end

    PRE & SHOCK & POST --> DELTA
    DELTA --> TRACE_COND
    TRACE_COND --> CASE1
    TRACE_COND --> CASE2
```

---

## Summary Matrix of Pipeline Mathematical Objects

| Pipeline Object | Mathematical Symbol | Domain / Type | Primary Equation / Mapping |
| :--- | :--- | :--- | :--- |
| **Observation Domain** | $\mathbb{X}$ | Set $\subset \mathbb{R}$ | $\mathbb{X} = [0, 100]$ |
| **Discrete State Space** | $\mathbb{S}$ | Finite Set | $\mathbb{S} = \{0, 1, 2\}$ |
| **Latent Balance Map** | $B_t$ | Functional $\mathbb{R}^2 \to \mathbb{R}$ | $B_t = 100 - |E_t - F_t|$ |
| **Transition Count** | $\mathbf{C}$ | Matrix $\mathbb{R}^{3 \times 3}$ | $C_{i,j} = \sum \mathbb{I}(S_k = i \land S_{k+1} = j)$ |
| **Stochastic Matrix** | $\mathbf{M}$ | Stochastic Matrix $\mathbb{R}^{3 \times 3}$ | $M_{i,j} = \frac{C_{i,j} + \epsilon}{\sum_k (C_{i,k} + \epsilon)}$ |
| **Stability Index** | $I_{stable}$ | Scalar Operator | $I_{stable} = \frac{1}{3} \text{Tr}(\mathbf{M})$ |
| **Escalation Score** | $R$ | Scalar Projection | $R = \mathbf{w}^T \mathbf{M}_{:,2}, \quad \mathbf{w} = [0.6, 0.25, 0.15]^T$ |
| **Feature Vector** | $\mathbf{z}$ | Vector $\mathbb{R}^{9 + d}$ | $\mathbf{z} = [\text{vec}(\mathbf{M})^T, \mathbf{d}^T]^T$ |
| **Binomial Hazard** | $p_t$ | Discrete Probability | $p_t = \max\left(0, \frac{40 - B_t}{100}\right)$ |
| **Cumulative Hazard** | $H(t)$ | Monotonic Integral | $H(t) = \sum_{k=0}^t -\ln(1 - p_k)$ |
| **Resilience Delta** | $\Delta_{res}$ | Causal Difference Operator | $\Delta_{res} = \lim_{t \to t_s^+} B_t - \lim_{t \to t_s^-} B_t$ |