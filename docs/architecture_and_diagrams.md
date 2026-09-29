# System Architecture & Diagrams

## 1. Dimensional Star Schema (ERD)

# Reconciled Clinical Star Schema ERD (Mermaid) - v2

```mermaid
erDiagram
    dim_behavioral_archetypes ||--o{ dim_users : "categorizes cohort (1:N)"
    dim_concept_dictionary ||--o{ fact_observations_mental : "defines metrics (1:N)"
    dim_users ||--o{ fact_encounters_daily : "logs encounters (1:N)"
    dim_users ||--o{ fact_state_transitions : "tracks state shifts (1:N)"
    dim_users ||--o{ fact_clinical_events : "experiences hazards (1:N)"
    fact_encounters_daily ||--|| fact_observations_mental : "contains observation (1:1)"
    sys_orchestration_job_runs ||--o{ sys_orchestration_events : "logs telemetry (1:N)"

    dim_concept_dictionary {
        int concept_id PK
        string concept_name
        float scale_min
        float scale_max
        string clinical_definition
        string clinical_scale_mapping
        timestamp created_at
        timestamp updated_at
    }

    dim_behavioral_archetypes {
        int archetype_id PK
        string archetype_name
        string archetype_category
        string description
        string baseline_traits
        float recovery_rate
        int task_drive
        timestamp created_at
        timestamp updated_at
    }

    dim_users {
        int user_id PK
        int age
        string gender
        string country
        string profession_category
        string education_level
        string marital_status
        string income_level
        float health_score
        string personality_type
        float introversion_score
        float risk_tolerance
        float life_satisfaction
        int mindfulness_routine
        float baseline_discipline
        float baseline_flexibility
        int archetype_id FK
        timestamp created_at
        timestamp updated_at
    }

    fact_encounters_daily {
        int encounter_id PK
        int user_id FK
        string date_str
        float work_hours
        float deep_work_hours
        float screen_time
        float burnout_index
        float state_persistence_rate
        float slip_rate
        timestamp created_at
        timestamp updated_at
    }

    fact_observations_mental {
        int observation_id PK
        int encounter_id FK
        float stress_level
        float focus_score
        float radical_acceptance_score
        float focused_reflection_time
        float cognitive_flexibility_index
        float daily_balance_index
        string markov_state
        float reflection_time_decay
        timestamp created_at
        timestamp updated_at
    }

    fact_state_transitions {
        int transition_id PK
        int user_id FK
        string previous_state
        string new_state
        string transition_date
        int days_in_previous_state
        float latent_balance_score
        float transition_probability
        timestamp created_at
        timestamp updated_at
    }

    fact_clinical_events {
        int event_id PK
        int user_id FK
        string event_type
        string event_date
        float severity_score
        float burnout_risk
        int burnout_event
        float resilience_delta
        int duration_days
        int event_observed
        timestamp created_at
        timestamp updated_at
    }

    sys_schema_version {
        int version_id PK
        string version_number
        string migration_name
        string description
        timestamp applied_at
        timestamp created_at
        timestamp updated_at
    }

    sys_orchestration_job_runs {
        int job_run_id PK
        string job_name
        string execution_mode
        string status
        string batch_number
        int num_users
        int num_days
        string db_path
        timestamp start_time
        timestamp end_time
        string error_message
        timestamp created_at
        timestamp updated_at
    }

    sys_orchestration_events {
        int event_id PK
        int job_run_id FK
        string event_type
        string component
        string message
        string telemetry_logs
        string metadata_json
        timestamp created_at
        timestamp updated_at
    }
```

---

## 2. End-to-End Data Flow

```mermaid
sequenceDiagram
    autonumber
    actor User/CLI
    participant Gen as Synthetic Data / CSV
    participant DW as EDW Database (SQLModel)
    participant MB as 3x3 Matrix Builder
    participant SM as Cohort State Machine
    participant ML as Logistic Model Trainer

    User/CLI->>Gen: Request Ingestion
    Gen->>DW: Write to fact_observation
    DW->>MB: Load longitudinal patient records
    MB->>MB: Construct 3x3 Normalized Matrix
    MB->>SM: Pass Transition Matrix DTO
    SM->>DW: Log transition to fact_cohort_state
    SM->>ML: Pass Feature Vector & Target Label
    ML->>User/CLI: Return Prediction & Risk Probabilities
```

---

## 3. Cohort State Machine Diagram

```mermaid
stateDiagram-v2
    [*] --> LOW_RISK
    LOW_RISK --> MODERATE_RISK : Escalation score > 0.15
    LOW_RISK --> HIGH_RISK_DETERIORATION : Escalation score > 0.40
    MODERATE_RISK --> HIGH_RISK_DETERIORATION : Escalation score > 0.40
    MODERATE_RISK --> LOW_RISK : Stabilization
    HIGH_RISK_DETERIORATION --> MODERATE_RISK : Clinical Intervention
    HIGH_RISK_DETERIORATION --> [*]
```
