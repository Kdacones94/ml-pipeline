# System Architecture & Diagrams

## 1. Dimensional Star Schema (ERD)

```mermaid
  erDiagram
dim_behavioral_archetypes ||--o{ dim_users : "categorizes"
  dim_users ||--o{ fact_encounters_daily : "logs" dim_users ||--o{ fact_state_transitions : "tracks" dim_users ||--o{ fact_clinical_events : "experiences" fact_encounters_daily ||--|| fact_observations_mental : "contains" sys_orchestration_job_runs ||--o{ sys_orchestration_events : "logs"

  dim_concept_dictionary {
	  int concept_id PK
	  string concept_name
	  float scale_min
	  float scale_max
	  string clinical_definition
	  timestamp created_at
	  timestamp updated_at
}

dim_behavioral_archetypes {
	int archetype_id PK
	string archetype_name
	string description
	timestamp created_at
	timestamp updated_at
	}

dim_users {
	int user_id PK
	int age
	string gender
	string profession_category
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
	float screen_time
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
	timestamp created_at
	timestamp updated_at
}

fact_clinical_events {
	int event_id PK
	int user_id FK
	string event_type
	string event_date
	float severity_score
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
	string metadata_json
	timestamp created_at
	timestamp updated_at }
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
