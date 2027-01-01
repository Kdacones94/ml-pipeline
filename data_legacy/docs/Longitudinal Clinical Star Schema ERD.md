# Longitudinal Clinical Star Schema & Behavioral State Engine — ERD

Below is the Entity-Relationship Diagram (ERD) modeled after the 7-table Longitudinal Clinical Star Schema specification. It details the dimensions, central facts, flow tables, and system orchestration metadata.

``` markdown

erDiagram
    %% ==========================================
    %% DIMENSIONS (Context & Baseline Traits)
    %% ==========================================
    
    dim_users {
        INTEGER user_id PK "Sequential patient identifier"
        INTEGER age "Patient age"
        STRING gender "Gender category"
        FLOAT baseline_discipline "Pre-study baseline discipline (0-100)"
        FLOAT baseline_flexibility "Pre-study baseline flexibility (0-100)"
        BOOLEAN mindfulness_routine "Daily grounding routine flag (0/1)"
        INTEGER archetype_id FK "Foreign key to dim_behavioral_archetypes"
        TIMESTAMP created_at "Record creation timestamp"
        TIMESTAMP updated_at "Record update timestamp"
    }

    dim_behavioral_archetypes {
        INTEGER archetype_id PK "Unique archetype identifier"
        STRING archetype_name "e.g., High-Drive / Low-Flexibility"
        STRING archetype_description "Detailed clinical behavioral profile"
        TIMESTAMP created_at "Record creation timestamp"
        TIMESTAMP updated_at "Record update timestamp"
    }

    dim_concept_dictionary {
        INTEGER concept_id PK "LOINC/SNOMED-style concept key"
        STRING concept_name "Standardized concept identifier"
        FLOAT scale_min "Lower bound limit"
        FLOAT scale_max "Upper bound limit"
        STRING clinical_definition "Clinical scale description and mapping"
        TIMESTAMP created_at "Record creation timestamp"
        TIMESTAMP updated_at "Record update timestamp"
    }

    %% ==========================================
    %% FACTS & FLOW TABLES (Longitudinal Data)
    %% ==========================================
    fact_encounters_daily {
        INTEGER log_id PK "Primary key per daily encounter"
        INTEGER user_id FK "Foreign key to dim_users"
        DATE encounter_date "Date of daily encounter"
        FLOAT work_hours "Daily deep work volume (hours)"
        FLOAT screen_time "Daily digital exposure (hours)"
        TIMESTAMP created_at "Record creation timestamp"
        TIMESTAMP updated_at "Record update timestamp"
    }

    fact_observations_mental {
        INTEGER observation_id PK "Primary key per mental observation"
        INTEGER log_id FK "1:1 binding to daily encounter log"
        INTEGER user_id FK "Foreign key to dim_users"
        FLOAT stress_level "Continuous stress measure (0-100)"
        FLOAT focus_score "Daily cognitive focus measure (0-100)"
        FLOAT radical_acceptance_score "Secular acceptance metric (0-100)"
        FLOAT focused_reflection_time "Time spent in reflection (minutes)"
        FLOAT cognitive_flexibility_index "Mindset adaptability score (0-100)"
        FLOAT mean_latent_balance "Derived equilibrium score"
        STRING current_state "Markov state: Stable, At-Risk, Critical"
        TIMESTAMP created_at "Record creation timestamp"
        TIMESTAMP updated_at "Record update timestamp"
    }

    fact_state_transitions {
        INTEGER transition_id PK "Unique state transition event key"
        INTEGER user_id FK "Foreign key to dim_users"
        DATE transition_date "Timestamp of Markov state shift"
        STRING previous_state "Outbound Markov state"
        STRING new_state "Inbound Markov state (previous_state != new_state)"
        INTEGER days_in_previous_state "State inertia counter"
        FLOAT latent_balance_score "Balance score triggering shift"
        TIMESTAMP created_at "Record creation timestamp"
        TIMESTAMP updated_at "Record update timestamp"
    }

    fact_clinical_events {
        INTEGER event_id PK "Unique clinical shock/event key"
        INTEGER user_id FK "Foreign key to dim_users"
        DATE event_timestamp "Timestamp of discrete shock"
        STRING event_type "Burnout Shock, Job Loss, Friction Shock"
        FLOAT severity_score "Clinical event severity (0-100)"
        BOOLEAN burnout_event "Binary indicator of terminal state event"
        FLOAT burnout_risk "Binomial hazard risk score (0.0-1.0)"
        TIMESTAMP created_at "Record creation timestamp"
        TIMESTAMP updated_at "Record update timestamp"
    }

    %% ==========================================
    %% SYSTEM ORCHESTRATION & AUDITING
    %% ==========================================
    sys_orchestration_job_runs {
        INTEGER run_id PK "Unique batch job run key"
        STRING batch_number "Batch identifier"
        STRING execution_mode "ingest, ml, or all"
        STRING run_status "PENDING, RUNNING, COMPLETED, FAILED"
        INTEGER num_users "Cohort population count"
        TIMESTAMP created_at "Record creation timestamp"
        TIMESTAMP updated_at "Record update timestamp"
    }

    sys_schema_version {
        INTEGER version_id PK "Schema version key"
        STRING version_number "e.g., v2.0.0"
        STRING migration_name "Name of schema migration"
        TIMESTAMP applied_at "Timestamp applied"
    }

    %% ==========================================
    %% RELATIONSHIPS
    %% ==========================================
    dim_behavioral_archetypes ||--o{ dim_users : "categorizes"
    dim_users ||--o{ fact_encounters_daily : "logs daily"
    dim_users ||--o{ fact_observations_mental : "records mental states"
    dim_users ||--o{ fact_state_transitions : "undergoes state shifts"
    dim_users ||--o{ fact_clinical_events : "experiences sparse shocks"
    fact_encounters_daily ||--|| fact_observations_mental : "1:1 encounter binding"

```

## Architectural Highlights

1. **Decoupled Dimensional Core:** `dim_users` links back to `dim_behavioral_archetypes` to establish individual baselines, while `dim_concept_dictionary` holds standard definitions and metric scale bounds (e.g., LOINC/SNOMED equivalents).

2. **Longitudinal Daily Encounters & Observations:** High-frequency, temporal measurements reside in `fact_encounters_daily` and are bound 1:1 with clinical observation scores in `fact_observations_mental`.

3. **Markov Sparse State Engine:** `fact_state_transitions` strictly tracks non-pseudo transitions where `previous_state != new_state`, recording duration/inertia via `days_in_previous_state`.

4. **Sparse Stochastic Events:** Emergent outcomes (such as burnout shocks or environmental friction events) are captured separately in `fact_clinical_events`.
