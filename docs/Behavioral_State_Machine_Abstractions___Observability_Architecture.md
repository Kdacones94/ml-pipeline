# Technical Specification: State Machine Abstractions, DTO Contracts & Observability Intermediaries

This specification defines the contract layer, data transport boundaries, versioning models, and observability intermediaries required to run a reliable, observable, and clinical-grade longitudinal behavioral state machine.

---

## 1. Abstract Base Classes (ABCs) required for the State Machine

To decouple state evaluation rules, persistence engines, telemetry, and clinical math, the architecture relies on five primary Abstract Class categories:

```mermaid
classDiagram
    class BaseEntityContract {
        <<Abstract>>
        +validate_invariants()*
        +to_dict()*
        +from_dict(data)*
    }
    
    class IStateTransitionEvaluator {
        <<Abstract>>
        +evaluate_transition(current_state, balance, metrics)*
        +build_transition_matrix(history)*
    }
    
    class IHazardEngine {
        <<Abstract>>
        +calculate_hazard_risk(state, balance)*
        +evaluate_emergent_event(risk_score)*
    }
    
    class IStateObserver {
        <<Abstract>>
        +on_state_changed(transition_dto)*
        +on_hazard_triggered(event_dto)*
        +on_validation_failure(error_dto)*
    }
    
    class IClinicalRepositoryAdapter {
        <<Abstract>>
        +persist_observation(observation_dto)*
        +persist_transition(transition_dto)*
        +get_patient_state_history(patient_id)*
    }

    BaseEntityContract <|-- DailyObservationDTO
    BaseEntityContract <|-- StateTransitionDTO
```

### A. Contract Interfaces

#### 1. `BaseEntityContract` (Data Integrity & Serialization)
Enforces structural integrity, type validation, and serialization routines across all runtime objects.
* **Key Methods:**
  * `validate_invariants()`: Ensures mathematical constraints are met (e.g., $0 \le \text{latent\_balance} \le 100$).
  * `to_dict()` / `from_dict()`: Enforces clean serialization boundaries between memory and database sinks.

#### 2. `IStateTransitionEvaluator` (Markov Core Logic)
Abstracts the state calculation from underlying transport or persistence code.
* **Key Methods:**
  * `evaluate_transition(patient_id, current_state, balance_score, daily_metrics) -> StateTransitionDTO`: Calculates whether a shift between $\text{Stable}(0)$, $\text{At-Risk}(1)$, or $\text{Critical}(2)$ occurs.
  * `build_transition_matrix(patient_history) -> TransitionMatrixDTO`: Computes the $3 \times 3$ stochastic transition matrix $\mathbf{M}$ over a sliding time window $\Delta t$.

#### 3. `IHazardEngine` (Stochastic Emergence)
Encapsulates non-deterministic event generation (e.g., burnout shocks) to allow swapping deterministic tests for probabilistic simulation engines.
* **Key Methods:**
  * `calculate_hazard_risk(state, latent_balance) -> float`: Computes probability $p_t = \max\left(0, \frac{40 - B_t}{100}\right)$.
  * `evaluate_emergent_event(risk_score) -> BinomialResult`: Executes the $np.random.binomial(1, p)$ draw.

#### 4. `IStateObserver` (Observability & Event Bus)
Applies the Observer pattern to decouple telemetry, logging, and metrics processing from state logic.
* **Key Methods:**
  * `on_state_changed(event: StateTransitionDTO)`: Called whenever a boundary cross occurs ($S_t \neq S_{t+1}$).
  * `on_hazard_triggered(event: ClinicalEventDTO)`: Triggered upon stochastic burnout events.
  * `on_validation_failure(error: DataAnomalyDTO)`: Fired when incoming runtime metrics breach clinical boundaries.

#### 5. `IClinicalRepositoryAdapter` (Storage Abstraction)
 decouples state machine execution from SQLite, PostgreSQL, or streaming pipelines.
* **Key Methods:**
  * `persist_observation(dto: DailyObservationDTO)`
  * `persist_transition(dto: StateTransitionDTO)`
  * `get_patient_state_history(patient_id: int, window_days: int)`

---

## 2. Runtime DTO Contracts (`dataclasses` with Slotted Immutability)

To guarantee high throughput ($100,000+$ records) and prevent accidental runtime mutability during matrix calculation, DTOs are declared as immutable with fixed memory allocation (`@dataclass(frozen=True, slots=True)`).

```python
from dataclasses import dataclass
from typing import Optional
from datetime import datetime

@dataclass(frozen=True, slots=True)
class DailyObservationDTO:
    """Immutable payload capturing daily mental observations."""
    observation_id: int
    patient_id: int
    encounter_id: int
    recorded_at: datetime
    stress_level: float                # 0.0 to 100.0
    focus_score: float                 # 0.0 to 100.0
    radical_acceptance_score: float    # 0.0 to 100.0
    focused_reflection_time: float     # Minutes
    schema_version: str = "v2.1"

    def validate_invariants(self) -> None:
        if not (0.0 <= self.stress_level <= 100.0):
            raise ValueError(f"stress_level out of bounds: {self.stress_level}")
        if not (0.0 <= self.radical_acceptance_score <= 100.0):
            raise ValueError(f"radical_acceptance_score out of bounds: {self.radical_acceptance_score}")

@dataclass(frozen=True, slots=True)
class StateTransitionDTO:
    """Carries sparse transition events when clinical state shifts."""
    transition_id: int
    patient_id: int
    previous_state: str                # 'Stable', 'At-Risk', 'Critical'
    new_state: str                     # Must NOT equal previous_state
    days_in_previous_state: int        # State inertia
    latent_balance: float              # B_t = 100 - |Effort - Acceptance|
    escalation_score: float            # Risk metric R = sum(w_i * M_i,2)
    timestamp: datetime
    schema_version: str = "v2.1"

    def validate_invariants(self) -> None:
        if self.previous_state == self.new_state:
            raise ValueError("Pseudo-transition detected: previous_state cannot equal new_state")

@dataclass(frozen=True, slots=True)
class TransitionMatrixDTO:
    """Represents a normalized 3x3 stochastic transition matrix."""
    patient_id: int
    matrix_3x3: tuple[tuple[float, float, float], ...]  # Right-stochastic (Row sum == 1.0)
    stability_indexncy temporal observations (fact_encounters_daily, fact_observations_mental, fact_state_transitions).

Architectural Domain	Legacy Flat-File Model	Refactored Star Schema Pipeline
Data Normalization	Pseudo-normalized 1:1 flat tables	Standardized Fact & Dimension tables optimized for cohort analysis
Temporal Depth	Static cross-sectional snapshots	90-day longitudinal random walks capturing subtle trajectory shifts
Nomenclature	Subjective / non-standard metrics	Secular clinical definitions (SNOMED/LOINC aligned)
Target Variable	Deterministic tautology (data leakage)	Stochastic emergent outcomes via probabilistic binomial hazard
: float                              # Tr(M) / 3
    calculated_at: datetime
```

---

## 3. Multi-Tier Data & Schema Versioning Strategy

Data versioning must happen at two distinct levels: **Structure (Schema)** and **Payload/Contract Data**.

```
                           ┌─────────────────────────────────────────┐
                           │      Global Pipeline Execution          │
                           └────────────────────┬────────────────────┘
                                                │
                 ┌──────────────────────────────┴──────────────────────────────┐
                 ▼                                                             ▼
┌─────────────────────────────────┐                           ┌─────────────────────────────────┐
│     1. DATABASE DDL VERSION     │                           │     2. PAYLOAD CONTRACT VERSION │
│      (sys_schema_version)       │                           │      (DTO schema_version)      │
├─────────────────────────────────┤                           ├─────────────────────────────────┤
│ • Tracks migrations             │                           │ • Embedded in DTO headers       │
│ • Tables, indexes, triggers     │                           │ • Upward/backward compatibility  │
│ • Applied timestamps            │                           │ • Prevents model drift errors   │
└─────────────────────────────────┘                           └─────────────────────────────────┘
```

### A. Database DDL Versioning (`sys_schema_version`)
Tracks physical database migrations and structural changes across deployments.

```sql
CREATE TABLE sys_schema_version (
    version_id INTEGER PRIMARY KEY AUTOINCREMENT,
    version_number TEXT NOT NULL,          -- e.g., 'v2.1.0'
    migration_name TEXT NOT NULL,          -- e.g., 'add_resilience_delta_column'
    applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    checksum TEXT NOT NULL                 -- SHA256 of the migration SQL
);
```

### B. Payload/Contract Versioning (`schema_version` attribute)
Every DTO payload carries a standard `schema_version` tag. 
* **Backward Compatibility:** If an updated State Machine receives a `v2.0` payload lacking `radical_acceptance_score`, a **Payload Adapter** maps legacy fields (`faith_score` $\to$ `radical_acceptance_score`) before passing data to the evaluator.

### C. Execution Run Auditing (`sys_orchestration_job_runs`)
Links each batch run or continuous stream execution to an explicit version and parameter set.

```sql
CREATE TABLE sys_orchestration_job_runs (
    job_run_id TEXT PRIMARY KEY,           -- e.g., 'RUN-2026-10-02-001'
    schema_version TEXT NOT NULL,          -- e.g., 'v2.1.0'
    execution_mode TEXT NOT NULL,          -- 'INGEST', 'STATE_EVAL', 'ML_INFERENCE'
    num_users_processed INTEGER,
    run_status TEXT NOT NULL,              -- 'PENDING', 'RUNNING', 'COMPLETED', 'FAILED'
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP
);
```

---

## 4. Observability & Reliability Intermediaries

To ensure the state machine is reliable, inspectable, and fault-tolerant during execution, four primary data intermediaries sit between raw data ingestion and the core Markov engine.

```
Incoming Stream ──► [ Intermediary 1: Quality Gate ] ──► [ Intermediary 2: Telemetry Logger ]
                                                                     │
                                                                     ▼
Database Sink   ◄── [ Intermediary 4: Lineage Tracker ] ◄── [ Intermediary 3: Anomaly Filter ]
```

### Intermediary 1: Data Quality Gate & Invariant Validator
* **Role:** Intercepts raw inputs before matrix or state recalculation.
* **Mechanism:** Runs invariant checks (`validate_invariants()`) and schema validation suites.
* **Action on Failure:** Blocks corrupted rows, increments dropped-record counters, and routes corrupted records to a Dead Letter Queue (DLQ).

### Intermediary 2: State Telemetry Logger (`sys_orchestration_events`)
* **Role:** Provides real-time execution logs for state engine debugging.
* **Mechanism:** Subscribes as an `IStateObserver` and records every boundary transition and stochastic hazard event into an append-only audit log.

```sql
CREATE TABLE sys_orchestration_events (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_run_id TEXT NOT NULL,
    patient_id INTEGER NOT NULL,
    event_type TEXT NOT NULL,              -- 'STATE_TRANSITION', 'HAZARD_TRIGGERED', 'ANOMALY'
    payload_json TEXT NOT NULL,            -- Serialized DTO
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (job_run_id) REFERENCES sys_orchestration_job_runs(job_run_id)
);
```

### Intermediary 3: Anomaly & Pseudo-Transition Filter

* **Role:** Guards the Markov state model against noise and invalid statistical inputs.
* **Filters:**
  1. **Pseudo-Transition Suppression:** Suppresses duplicate transition records where $S_{t} == S_{t+1}$, maintaining strict $O(1)$ matrix sparse transition logs.
  2. **Sudden Velocity Spikes:** Flags unrealistic single-day variance (e.g., stress level jumping from $10.0$ to $99.0$ in 1 second) for human-in-the-loop clinical review.

### Intermediary 4: Lineage & Provenance Tracker

* **Role:** Tracks whether a clinical event was **Deterministic** (e.g., Latent Balance dropping below 40) or **Stochastic** (e.g., Binomial draw $p = 0.25$ succeeding).

* **Value:** Critical for biostatistical audits, ensuring that ML model training sets do not mix hardcoded target identities with probabilistic outputs.

---

## Summary Matrix of Architecture Components

| Component Tier | Interface / Artifact | Core Function |
| :--- | :--- | :--- |
| **Contracts** | `BaseEntityContract` | Invariant enforcement and schema validation |
| **State Logic** | `IStateTransitionEvaluator` | State boundary & $3 \times 3$ matrix construction |
| **Emergence** | `IHazardEngine` | $Binomial(1, p)$ stochastic burnout calculation |
| **Observability** | `IStateObserver` | Decoupled event logging & alert dispatching |
| **Transport** | `@dataclass(slots=True, frozen=True)` | Immutable runtime data transport objects |
| **Versioning** | `sys_schema_version` & DTO header | Schema migration tracking and payload versioning |
| **Reliability** | Data Quality Gate & Anomaly Filter | Pseudo-transition suppression & DLQ routing |