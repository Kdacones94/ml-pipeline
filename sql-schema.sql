-- ============================================================================ -- Longitudinal Clinical Star Schema & System Metadata Tables -- Database Engine: SQLite / ANSI SQL Compatible -- ============================================================================

-- System Metadata & Pipeline Tracking Tables
-- Tracks DDL migrations and structural database schema versions
CREATE TABLE IF NOT EXISTS sys_schema_version (
    version_id INTEGER PRIMARY KEY AUTOINCREMENT,
    version_number TEXT NOT NULL,
    migration_name TEXT NOT NULL,
    description TEXT,
    applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    checksum TEXT NOT NULL
);

-- Tracks execution runs for ingestion and ML pipeline processes
CREATE TABLE IF NOT EXISTS sys_orchestration_job_runs (
    job_run_id INTEGER PRIMARY KEY AUTOINCREMENT,
    batch_number TEXT NOT NULL UNIQUE,
    execution_mode TEXT NOT NULL CHECK (execution_mode IN ('ingest', 'ml', 'all')),
    run_status TEXT NOT NULL CHECK (run_status IN ('PENDING', 'RUNNING', 'COMPLETED', 'FAILED')),
    num_users INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Telemetry and audit log events associated with orchestration job runs
CREATE TABLE IF NOT EXISTS sys_orchestration_events (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_run_id INTEGER NOT NULL,
    telemetry_logs TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (job_run_id) REFERENCES sys_orchestration_job_runs(job_run_id) ON DELETE CASCADE
);

-- ============================================================================
-- Dimension Tables: User, Archetypes, and Clinical Test Metadata
-- ============================================================================

-- Interoperability lookup dictionary for clinical/behavioral metric definitions (LOINC/SNOMED)
CREATE TABLE IF NOT EXISTS dim_concept_dictionary (
    concept_id INTEGER PRIMARY KEY AUTOINCREMENT,
    concept_name TEXT NOT NULL UNIQUE,
    scale_min REAL NOT NULL DEFAULT 0.0,
    scale_max REAL NOT NULL DEFAULT 100.0,
    clinical_definition TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Lookup profiles for baseline behavioral tendencies and coping archetypes
CREATE TABLE IF NOT EXISTS dim_behavioral_archetypes (
    archetype_id INTEGER PRIMARY KEY AUTOINCREMENT,
    archetype_name VARCHAR(50) NOT NULL UNIQUE,
    archetype_category TEXT NOT NULL,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Master patient index capturing static demographic traits and baseline metrics
CREATE TABLE IF NOT EXISTS dim_users (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    age INTEGER CHECK (age >= 0),
    gender TEXT CHECK (gender IN ('Male', 'Female', 'Non-Binary', 'Other')),
    profession TEXT,
    mindfulness_routine INTEGER NOT NULL DEFAULT 0 CHECK (mindfulness_routine IN (0, 1)),
    baseline_discipline REAL CHECK (baseline_discipline BETWEEN 0.0 AND 100.0),
    baseline_flexibility REAL CHECK (baseline_flexibility BETWEEN 0.0 AND 100.0),
    archetype_id INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (archetype_id) REFERENCES dim_behavioral_archetypes(archetype_id) ON DELETE SET NULL
);

-- Macro-level test type catalog tracking instrument families and version iterations
CREATE TABLE IF NOT EXISTS dim_test_types (
    test_type_id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_type_code TEXT NOT NULL UNIQUE,
    test_number TEXT,
    test_versions TEXT NOT NULL,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Specific clinical instrument definitions linked to test types (Provenance & Lineage Registry)
CREATE TABLE IF NOT EXISTS dim_tests (
    test_id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_type_id INTEGER NOT NULL,
    test_name TEXT NOT NULL UNIQUE,
    test_description TEXT,
    test_clinical_measurements TEXT,
    test_classification TEXT,
    schema_version TEXT DEFAULT 'v2.1',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (test_type_id) REFERENCES dim_test_types(test_type_id) ON DELETE CASCADE
);

-- Question lookup table storing ordinal position, categories, and question formatting rules
CREATE TABLE IF NOT EXISTS dim_test_questions (
    question_id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_id INTEGER NOT NULL,
    question_number INTEGER NOT NULL,
    question_category TEXT,
    question_format TEXT CHECK (question_format IN ('Yes/No', 'Multiple Choice', 'Ranking', 'Likert', 'Numeric', 'Text')),
    question_text TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (test_id) REFERENCES dim_tests(test_id) ON DELETE CASCADE,
    UNIQUE (test_id, question_number)
);

-- ============================================================================
-- Fact & Flow Tables
-- ============================================================================

-- Actionable daily encounter logs for deep work and screen interaction times
CREATE TABLE IF NOT EXISTS fact_encounters_daily (
    encounter_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    encounter_date DATE NOT NULL,
    work_hours REAL CHECK (work_hours BETWEEN 0.0 AND 24.0),
    screen_time REAL CHECK (screen_time BETWEEN 0.0 AND 24.0),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES dim_users(user_id) ON DELETE CASCADE,
    UNIQUE (user_id, encounter_date)
);

-- Daily high-frequency clinical mental state observations bound 1:1 to encounters
CREATE TABLE IF NOT EXISTS fact_observations_mental (
    observation_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    encounter_id INTEGER NOT NULL UNIQUE,
    recorded_at TIMESTAMP NOT NULL,
    stress_level REAL CHECK (stress_level BETWEEN 0.0 AND 100.0),
    focus_score REAL CHECK (focus_score BETWEEN 0.0 AND 100.0),
    radical_acceptance_score REAL CHECK (radical_acceptance_score BETWEEN 0.0 AND 100.0),
    focused_reflection_time REAL CHECK (focused_reflection_time >= 0.0),
    cognitive_flexibility_index REAL CHECK (cognitive_flexibility_index BETWEEN 0.0 AND 100.0),
    latent_balance REAL CHECK (latent_balance BETWEEN 0.0 AND 100.0),
    current_state TEXT CHECK (current_state IN ('Stable', 'At-Risk', 'Critical')),
    schema_version TEXT DEFAULT 'v2.1',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES dim_users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (encounter_id) REFERENCES fact_encounters_daily(encounter_id) ON DELETE CASCADE
);

-- Sparse Markov transition table tracking shifts across clinical states without pseudo-transitions
CREATE TABLE IF NOT EXISTS fact_state_transitions (
    transition_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    previous_state TEXT NOT NULL CHECK (previous_state IN ('Stable', 'At-Risk', 'Critical')),
    new_state TEXT NOT NULL CHECK (new_state IN ('Stable', 'At-Risk', 'Critical')),
    days_in_previous_state INTEGER NOT NULL CHECK (days_in_previous_state >= 0),
    latent_balance REAL CHECK (latent_balance BETWEEN 0.0 AND 100.0),
    escalation_score REAL,
    transition_timestamp TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    schema_version TEXT DEFAULT 'v2.1',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES dim_users(user_id) ON DELETE CASCADE,
    CONSTRAINT chk_no_pseudo_transition CHECK (previous_state <> new_state)
);

-- Sparse event log capturing emergent clinical/life shocks and stochastic burnout occurrences
CREATE TABLE IF NOT EXISTS fact_clinical_events (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    encounter_id INTEGER,
    event_type TEXT NOT NULL,
    severity_score REAL CHECK (severity_score BETWEEN 0.0 AND 10.0),
    burnout_risk REAL CHECK (burnout_risk BETWEEN 0.0 AND 1.0),
    burnout_event_indicator INTEGER DEFAULT 0 CHECK (burnout_event_indicator IN (0, 1)),
    resilience_delta REAL,
    event_timestamp TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES dim_users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (encounter_id) REFERENCES fact_encounters_daily(encounter_id) ON DELETE SET NULL
);

-- Completion session / attempt table tracking patient survey engagement lifecycles
CREATE TABLE IF NOT EXISTS fact_survey_sessions (
    completion_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    test_id INTEGER NOT NULL,
    encounter_id INTEGER,
    session_status TEXT NOT NULL CHECK (session_status IN ('Assigned', 'In-Progress', 'Completed', 'Expired')),
    assigned_date DATE,
    scheduled_completion_date DATE,
    completed_at TIMESTAMP,
    device_type TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES dim_users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (test_id) REFERENCES dim_tests(test_id) ON DELETE CASCADE,
    FOREIGN KEY (encounter_id) REFERENCES fact_encounters_daily(encounter_id) ON DELETE SET NULL
);

-- Item-Response Flow Table: captures granular raw answers per question per survey session attempt
CREATE TABLE IF NOT EXISTS flow_survey_item_responses (
    response_id INTEGER PRIMARY KEY AUTOINCREMENT,
    completion_id INTEGER NOT NULL,
    question_id INTEGER NOT NULL,
    raw_response_value TEXT NOT NULL,
    normalized_score REAL,
    is_skipped_flag INTEGER DEFAULT 0 CHECK (is_skipped_flag IN (0, 1)),
    response_latency_seconds REAL CHECK (response_latency_seconds >= 0.0),
    presented_at TIMESTAMP,
    submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (completion_id) REFERENCES fact_survey_sessions(completion_id) ON DELETE CASCADE,
    FOREIGN KEY (question_id) REFERENCES dim_test_questions(question_id) ON DELETE CASCADE,
    UNIQUE (completion_id, question_id)
);

-- Daily Clinical Score Flow Table: tracks daily rolled-up instrument scores, severity tiers, and temporal deltas
CREATE TABLE IF NOT EXISTS flow_survey_daily_scores (
    daily_score_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    test_id INTEGER NOT NULL,
    assessment_date DATE NOT NULL,
    completion_sequence_num INTEGER,
    total_raw_score REAL NOT NULL,
    clinical_severity_tier TEXT,
    delta_from_baseline REAL,
    delta_from_prior_day REAL,
    is_complete_assessment_flag INTEGER DEFAULT 1 CHECK (is_complete_assessment_flag IN (0, 1)),
    missing_item_count INTEGER DEFAULT 0 CHECK (missing_item_count >= 0),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES dim_users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (test_id) REFERENCES dim_tests(test_id) ON DELETE CASCADE,
    UNIQUE (user_id, test_id, assessment_date)
);

-- ============================================================================
-- Performance Indexes
-- ============================================================================
CREATE INDEX IF NOT EXISTS idx_encounters_user_date ON fact_encounters_daily (user_id, encounter_date);
CREATE INDEX IF NOT EXISTS idx_observations_user ON fact_observations_mental (user_id);
CREATE INDEX IF NOT EXISTS idx_transitions_user ON fact_state_transitions (user_id);
CREATE INDEX IF NOT EXISTS idx_events_user_timestamp ON fact_clinical_events (user_id, event_timestamp);
CREATE INDEX IF NOT EXISTS idx_tests_type ON dim_tests (test_type_id);
CREATE INDEX IF NOT EXISTS idx_questions_test ON dim_test_questions (test_id);
CREATE INDEX IF NOT EXISTS idx_survey_sessions_user ON fact_survey_sessions (user_id);
CREATE INDEX IF NOT EXISTS idx_survey_sessions_test ON fact_survey_sessions (test_id);
CREATE INDEX IF NOT EXISTS idx_item_responses_completion ON flow_survey_item_responses (completion_id);
CREATE INDEX IF NOT EXISTS idx_daily_scores_user_date ON flow_survey_daily_scores (user_id, assessment_date);

-- ============================================================================
-- SQLite Triggers for automated updated_at maintenance
-- ============================================================================
CREATE TRIGGER IF NOT EXISTS trg_update_sys_job_runs AFTER UPDATE ON sys_orchestration_job_runs 
BEGIN UPDATE sys_orchestration_job_runs SET updated_at = CURRENT_TIMESTAMP WHERE job_run_id = NEW.job_run_id; END;

CREATE TRIGGER IF NOT EXISTS trg_update_dim_users AFTER UPDATE ON dim_users 
BEGIN UPDATE dim_users SET updated_at = CURRENT_TIMESTAMP WHERE user_id = NEW.user_id; END;

CREATE TRIGGER IF NOT EXISTS trg_update_fact_observations AFTER UPDATE ON fact_observations_mental 
BEGIN UPDATE fact_observations_mental SET updated_at = CURRENT_TIMESTAMP WHERE observation_id = NEW.observation_id; END;

CREATE TRIGGER IF NOT EXISTS trg_update_dim_test_types AFTER UPDATE ON dim_test_types 
BEGIN UPDATE dim_test_types SET updated_at = CURRENT_TIMESTAMP WHERE test_type_id = NEW.test_type_id; END;

CREATE TRIGGER IF NOT EXISTS trg_update_dim_tests AFTER UPDATE ON dim_tests 
BEGIN UPDATE dim_tests SET updated_at = CURRENT_TIMESTAMP WHERE test_id = NEW.test_id; END;

CREATE TRIGGER IF NOT EXISTS trg_update_dim_test_questions AFTER UPDATE ON dim_test_questions 
BEGIN UPDATE dim_test_questions SET updated_at = CURRENT_TIMESTAMP WHERE question_id = NEW.question_id; END;

CREATE TRIGGER IF NOT EXISTS trg_update_fact_survey_sessions AFTER UPDATE ON fact_survey_sessions 
BEGIN UPDATE fact_survey_sessions SET updated_at = CURRENT_TIMESTAMP WHERE completion_id = NEW.completion_id; END;

CREATE TRIGGER IF NOT EXISTS trg_update_flow_survey_daily_scores AFTER UPDATE ON flow_survey_daily_scores 
BEGIN UPDATE flow_survey_daily_scores SET updated_at = CURRENT_TIMESTAMP WHERE daily_score_id = NEW.daily_score_id; END;