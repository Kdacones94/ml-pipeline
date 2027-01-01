-- Study, Subject, Visit, and Assessment Tables DDL
-- The four core types — strictly 1-N, 3NF
-- Run after core OLTP schema

PRAGMA foreign_keys = ON;

CREATE TABLE studies (
    study_id INTEGER PRIMARY KEY,
    study_code VARCHAR(40) UNIQUE NOT NULL,
    study_name VARCHAR(150) NOT NULL,
    description TEXT,
    start_date DATE,
    end_date DATE,
    status VARCHAR(20)
);

CREATE TABLE study_subjects (
    subject_id INTEGER PRIMARY KEY,
    study_id INTEGER NOT NULL,
    patient_id INTEGER NOT NULL,
    enrollment_date DATE NOT NULL,
    withdrawal_date DATE,
    subject_status VARCHAR(20),
    FOREIGN KEY (study_id) REFERENCES studies(study_id),
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id)
);

CREATE TABLE study_visits (
    visit_id INTEGER PRIMARY KEY,
    subject_id INTEGER NOT NULL,
    encounter_id INTEGER,
    visit_code VARCHAR(40),
    scheduled_date DATE,
    actual_date DATE,
    visit_status VARCHAR(20),
    FOREIGN KEY (subject_id) REFERENCES study_subjects(subject_id),
    FOREIGN KEY (encounter_id) REFERENCES encounters(encounter_id)
);

CREATE TABLE study_assessments (
    study_assessment_id INTEGER PRIMARY KEY,
    visit_id INTEGER NOT NULL,
    assessment_code VARCHAR(30),
    administered_at TIMESTAMP,
    total_score FLOAT,
    notes TEXT,
    FOREIGN KEY (visit_id) REFERENCES study_visits(visit_id),
    FOREIGN KEY (assessment_code) REFERENCES ref_assessment_code(assessment_code)
);
