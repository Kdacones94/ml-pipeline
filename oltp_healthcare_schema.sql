-- OLTP Healthcare Database DDL
-- Substance Use Recovery Operational System
-- SQLite-compatible; easily portable to PostgreSQL / SQL Server

PRAGMA foreign_keys = ON;

CREATE TABLE patients (
    patient_id INTEGER PRIMARY KEY,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    date_of_birth DATE NOT NULL,
    gender VARCHAR(20),
    current_recovery_status VARCHAR(30),
    primary_substance VARCHAR(50),
    archetype_code VARCHAR(30),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP
);

CREATE TABLE providers (
    provider_id INTEGER PRIMARY KEY,
    first_name VARCHAR(50),
    last_name VARCHAR(50),
    role VARCHAR(40),
    specialty VARCHAR(50)
);

CREATE TABLE encounters (
    encounter_id INTEGER PRIMARY KEY,
    patient_id INTEGER NOT NULL,
    provider_id INTEGER,
    encounter_datetime TIMESTAMP NOT NULL,
    encounter_type VARCHAR(40),
    location VARCHAR(100),
    status VARCHAR(20),
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id),
    FOREIGN KEY (provider_id) REFERENCES providers(provider_id)
);

CREATE TABLE assessments (
    assessment_id INTEGER PRIMARY KEY,
    encounter_id INTEGER NOT NULL,
    patient_id INTEGER NOT NULL,
    assessment_code VARCHAR(30),
    administered_at TIMESTAMP NOT NULL,
    total_score FLOAT,
    FOREIGN KEY (encounter_id) REFERENCES encounters(encounter_id),
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id)
);

CREATE TABLE assessment_responses (
    response_id INTEGER PRIMARY KEY,
    assessment_id INTEGER NOT NULL,
    item_code VARCHAR(40) NOT NULL,
    response_value VARCHAR(100),
    response_score FLOAT,
    FOREIGN KEY (assessment_id) REFERENCES assessments(assessment_id)
);

CREATE TABLE recovery_capital_scores (
    capital_score_id INTEGER PRIMARY KEY,
    assessment_id INTEGER NOT NULL,
    patient_id INTEGER NOT NULL,
    personal_capital FLOAT,
    social_capital FLOAT,
    physical_capital FLOAT,
    cultural_capital FLOAT,
    total_recovery_capital FLOAT,
    scored_at TIMESTAMP,
    FOREIGN KEY (assessment_id) REFERENCES assessments(assessment_id),
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id)
);

CREATE TABLE observations (
    observation_id INTEGER PRIMARY KEY,
    encounter_id INTEGER NOT NULL,
    patient_id INTEGER NOT NULL,
    concept_code VARCHAR(40),
    value_numeric FLOAT,
    value_text VARCHAR(100),
    observed_at TIMESTAMP NOT NULL,
    FOREIGN KEY (encounter_id) REFERENCES encounters(encounter_id),
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id)
);

CREATE TABLE diagnoses (
    diagnosis_id INTEGER PRIMARY KEY,
    patient_id INTEGER NOT NULL,
    encounter_id INTEGER,
    diagnosis_code VARCHAR(20),
    diagnosis_description VARCHAR(200),
    onset_date DATE,
    resolution_date DATE,
    status VARCHAR(20),
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id),
    FOREIGN KEY (encounter_id) REFERENCES encounters(encounter_id)
);

CREATE TABLE medications (
    medication_id INTEGER PRIMARY KEY,
    patient_id INTEGER NOT NULL,
    encounter_id INTEGER,
    medication_name VARCHAR(100),
    dose VARCHAR(50),
    frequency VARCHAR(50),
    start_date DATE,
    end_date DATE,
    is_mat BOOLEAN,
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id),
    FOREIGN KEY (encounter_id) REFERENCES encounters(encounter_id)
);

CREATE TABLE life_events (
    life_event_id INTEGER PRIMARY KEY,
    patient_id INTEGER NOT NULL,
    event_date DATE NOT NULL,
    event_type VARCHAR(50),
    severity INTEGER,
    notes TEXT,
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id)
);

CREATE TABLE relapse_events (
    relapse_event_id INTEGER PRIMARY KEY,
    patient_id INTEGER NOT NULL,
    encounter_id INTEGER,
    event_datetime TIMESTAMP NOT NULL,
    substance VARCHAR(50),
    severity VARCHAR(20),
    self_reported BOOLEAN,
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id),
    FOREIGN KEY (encounter_id) REFERENCES encounters(encounter_id)
);

CREATE TABLE care_plans (
    care_plan_id INTEGER PRIMARY KEY,
    patient_id INTEGER NOT NULL,
    created_at TIMESTAMP,
    goal_summary TEXT,
    status VARCHAR(20),
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id)
);

-- Useful indexes for common operational queries
CREATE INDEX idx_encounters_patient ON encounters(patient_id);
CREATE INDEX idx_encounters_datetime ON encounters(encounter_datetime);
CREATE INDEX idx_assessments_patient ON assessments(patient_id);
CREATE INDEX idx_observations_patient ON observations(patient_id);
CREATE INDEX idx_relapse_patient ON relapse_events(patient_id);
CREATE INDEX idx_life_events_patient ON life_events(patient_id);

-- ---------------------------------------------------------------------------
-- CDC (Change Data Capture) — OLTP
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS cdc_oltp_change_log (
    change_id INTEGER PRIMARY KEY,
    table_name VARCHAR(60) NOT NULL,
    operation VARCHAR(10) NOT NULL,          -- INSERT / UPDATE / DELETE
    primary_key_value VARCHAR(100) NOT NULL,
    changed_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    changed_by VARCHAR(60),
    old_values TEXT,                         -- JSON snapshot before change
    new_values TEXT                          -- JSON snapshot after change
);

CREATE TABLE IF NOT EXISTS cdc_oltp_high_water_mark (
    table_name VARCHAR(60) PRIMARY KEY,
    last_change_id INTEGER NOT NULL,
    last_extracted_at TIMESTAMP
);
