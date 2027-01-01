-- Computed Tables, Definition Tables, and Process-Flow DDL
-- Strictly 1-N or standalone. Remains in 3NF.
-- Run after core + supplementary schemas.

PRAGMA foreign_keys = ON;

-- Definition tables
CREATE TABLE calculation_definitions (
    calculation_id INTEGER PRIMARY KEY,
    calculation_code VARCHAR(40) UNIQUE NOT NULL,
    calculation_name VARCHAR(80) NOT NULL,
    formula_expression TEXT,
    description TEXT,
    is_active BOOLEAN DEFAULT 1
);

CREATE TABLE process_flow_definitions (
    flow_id INTEGER PRIMARY KEY,
    flow_code VARCHAR(40) UNIQUE NOT NULL,
    flow_name VARCHAR(100) NOT NULL,
    description TEXT,
    is_active BOOLEAN DEFAULT 1
);

CREATE TABLE process_flow_steps (
    flow_step_id INTEGER PRIMARY KEY,
    flow_id INTEGER NOT NULL,
    step_sequence INTEGER NOT NULL,
    step_name VARCHAR(80) NOT NULL,
    step_type VARCHAR(30),
    related_service_code VARCHAR(40),
    related_calculation_code VARCHAR(40),
    next_step_on_success INTEGER,
    FOREIGN KEY (flow_id) REFERENCES process_flow_definitions(flow_id),
    FOREIGN KEY (related_service_code) REFERENCES service_catalog(service_code),
    FOREIGN KEY (related_calculation_code) REFERENCES calculation_definitions(calculation_code)
);

-- Computed / materialized result tables
CREATE TABLE computed_recovery_balance (
    computed_id INTEGER PRIMARY KEY,
    encounter_id INTEGER NOT NULL UNIQUE,
    patient_id INTEGER NOT NULL,
    personal_capital FLOAT,
    social_capital FLOAT,
    physical_capital FLOAT,
    cultural_capital FLOAT,
    total_recovery_capital FLOAT,
    recovery_balance FLOAT,
    calculation_code VARCHAR(40),
    computed_at TIMESTAMP NOT NULL,
    FOREIGN KEY (encounter_id) REFERENCES encounters(encounter_id),
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id),
    FOREIGN KEY (calculation_code) REFERENCES calculation_definitions(calculation_code)
);

CREATE TABLE computed_daily_state (
    state_computed_id INTEGER PRIMARY KEY,
    encounter_id INTEGER NOT NULL UNIQUE,
    patient_id INTEGER NOT NULL,
    recovery_balance FLOAT,
    derived_state VARCHAR(20),
    computed_at TIMESTAMP NOT NULL,
    FOREIGN KEY (encounter_id) REFERENCES encounters(encounter_id),
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id)
);

CREATE TABLE patient_recovery_summary (
    summary_id INTEGER PRIMARY KEY,
    patient_id INTEGER NOT NULL UNIQUE,
    current_total_capital FLOAT,
    current_recovery_balance FLOAT,
    current_state VARCHAR(20),
    last_assessment_date DATE,
    last_relapse_date DATE,
    refreshed_at TIMESTAMP NOT NULL,
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id)
);

-- Sample calculation definitions
INSERT INTO calculation_definitions (calculation_code, calculation_name, formula_expression) VALUES
('RECOVERY_BALANCE', 'Recovery Balance', '100 - ABS(focus_score - radical_acceptance_score)'),
('TOTAL_CAPITAL', 'Total Recovery Capital', 'personal + social + physical + cultural'),
('RELAPSE_HAZARD', 'Relapse Hazard', 'MAX(0, (40 - recovery_balance) / 100) * hazard_multiplier');
