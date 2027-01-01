-- Supplementary Tables DDL
-- Strictly 1-N relationships — no junction tables
-- Run after the core OLTP schema

PRAGMA foreign_keys = ON;

-- Reference tables
CREATE TABLE ref_recovery_status (
    status_code VARCHAR(30) PRIMARY KEY,
    status_name VARCHAR(50) NOT NULL,
    description TEXT,
    is_active BOOLEAN DEFAULT 1
);

CREATE TABLE ref_encounter_type (
    encounter_type_code VARCHAR(40) PRIMARY KEY,
    encounter_type_name VARCHAR(80) NOT NULL,
    is_billable BOOLEAN,
    typical_duration_minutes INTEGER
);

CREATE TABLE ref_assessment_code (
    assessment_code VARCHAR(30) PRIMARY KEY,
    assessment_name VARCHAR(100) NOT NULL,
    domain VARCHAR(40),
    item_count INTEGER,
    score_min FLOAT,
    score_max FLOAT
);

CREATE TABLE ref_event_type (
    event_type_code VARCHAR(50) PRIMARY KEY,
    event_type_name VARCHAR(80) NOT NULL,
    category VARCHAR(30),
    default_severity INTEGER
);

CREATE TABLE ref_provider_role (
    role_code VARCHAR(40) PRIMARY KEY,
    role_name VARCHAR(60) NOT NULL
);

CREATE TABLE ref_concept_dictionary (
    concept_code VARCHAR(40) PRIMARY KEY,
    concept_name VARCHAR(80) NOT NULL,
    domain VARCHAR(40),
    scale_min FLOAT,
    scale_max FLOAT,
    unit VARCHAR(20)
);

CREATE TABLE service_catalog (
    service_code VARCHAR(40) PRIMARY KEY,
    service_name VARCHAR(100) NOT NULL,
    category VARCHAR(40),
    is_billable BOOLEAN
);

-- Workflow tables (all 1-N)
CREATE TABLE workflow_definitions (
    workflow_id INTEGER PRIMARY KEY,
    workflow_code VARCHAR(40) UNIQUE NOT NULL,
    workflow_name VARCHAR(100) NOT NULL,
    description TEXT,
    is_active BOOLEAN DEFAULT 1
);

CREATE TABLE workflow_steps (
    step_id INTEGER PRIMARY KEY,
    workflow_id INTEGER NOT NULL,
    step_sequence INTEGER NOT NULL,
    step_name VARCHAR(80) NOT NULL,
    required_service_code VARCHAR(40),
    expected_duration_minutes INTEGER,
    FOREIGN KEY (workflow_id) REFERENCES workflow_definitions(workflow_id),
    FOREIGN KEY (required_service_code) REFERENCES service_catalog(service_code)
);

CREATE TABLE workflow_instances (
    instance_id INTEGER PRIMARY KEY,
    workflow_id INTEGER NOT NULL,
    patient_id INTEGER NOT NULL,
    started_at TIMESTAMP NOT NULL,
    completed_at TIMESTAMP,
    status VARCHAR(20),
    FOREIGN KEY (workflow_id) REFERENCES workflow_definitions(workflow_id),
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id)
);

CREATE TABLE workflow_step_executions (
    execution_id INTEGER PRIMARY KEY,
    instance_id INTEGER NOT NULL,
    step_id INTEGER NOT NULL,
    encounter_id INTEGER,
    executed_at TIMESTAMP,
    status VARCHAR(20),
    FOREIGN KEY (instance_id) REFERENCES workflow_instances(instance_id),
    FOREIGN KEY (step_id) REFERENCES workflow_steps(step_id),
    FOREIGN KEY (encounter_id) REFERENCES encounters(encounter_id)
);

-- Note: encounters table should have a single service_code column:
-- ALTER TABLE encounters ADD COLUMN service_code VARCHAR(40) REFERENCES service_catalog(service_code);

-- Sample seed data
INSERT INTO ref_recovery_status (status_code, status_name) VALUES
('REMISSION', 'Remission'),
('AT_RISK', 'At Risk'),
('RELAPSE_RISK', 'Relapse Risk'),
('ACTIVE_USE', 'Active Use');

INSERT INTO ref_event_type (event_type_code, event_type_name, category) VALUES
('JOB_LOSS', 'Job Loss', 'Life Event'),
('BEREAVEMENT', 'Bereavement', 'Life Event'),
('FINANCIAL_SHOCK', 'Financial Shock', 'Life Event'),
('DIVORCE_SEPARATION', 'Divorce or Separation', 'Life Event'),
('MAJOR_RELOCATION', 'Major Relocation', 'Life Event'),
('RELAPSE', 'Relapse', 'Relapse');

INSERT INTO ref_assessment_code (assessment_code, assessment_name, domain) VALUES
('BARC-10', 'Brief Assessment of Recovery Capital', 'Recovery Capital'),
('MIRC', 'Multidimensional Inventory of Recovery Capital', 'Recovery Capital'),
('PHQ-9', 'Patient Health Questionnaire-9', 'Depression'),
('GAD-7', 'Generalized Anxiety Disorder-7', 'Anxiety');

INSERT INTO service_catalog (service_code, service_name, category) VALUES
('ASSESS_RC', 'Recovery Capital Assessment', 'Assessment'),
('COUNSEL_IND', 'Individual Counseling', 'Counseling'),
('PEER_SUPPORT', 'Peer Support Session', 'Peer Support'),
('MAT_MGMT', 'Medication Management', 'Medication Management');
