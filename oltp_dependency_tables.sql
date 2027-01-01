-- Dependency-Tracing Tables DDL
-- Strictly 1-N child tables — no many-to-many junctions
-- Run after core + supplementary schemas

PRAGMA foreign_keys = ON;

CREATE TABLE workflow_step_dependencies (
    dependency_id INTEGER PRIMARY KEY,
    step_id INTEGER NOT NULL,
    depends_on_step_id INTEGER,
    depends_on_service_code VARCHAR(40),
    dependency_type VARCHAR(30),
    sequence_order INTEGER,
    FOREIGN KEY (step_id) REFERENCES workflow_steps(step_id),
    FOREIGN KEY (depends_on_step_id) REFERENCES workflow_steps(step_id),
    FOREIGN KEY (depends_on_service_code) REFERENCES service_catalog(service_code)
);

CREATE TABLE assessment_dependencies (
    assessment_dependency_id INTEGER PRIMARY KEY,
    assessment_code VARCHAR(30) NOT NULL,
    required_encounter_type VARCHAR(40),
    required_service_code VARCHAR(40),
    notes TEXT,
    FOREIGN KEY (assessment_code) REFERENCES ref_assessment_code(assessment_code),
    FOREIGN KEY (required_encounter_type) REFERENCES ref_encounter_type(encounter_type_code),
    FOREIGN KEY (required_service_code) REFERENCES service_catalog(service_code)
);

CREATE TABLE service_dependencies (
    service_dependency_id INTEGER PRIMARY KEY,
    service_code VARCHAR(40) NOT NULL,
    depends_on_service_code VARCHAR(40),
    required_provider_role VARCHAR(40),
    dependency_type VARCHAR(30),
    FOREIGN KEY (service_code) REFERENCES service_catalog(service_code),
    FOREIGN KEY (depends_on_service_code) REFERENCES service_catalog(service_code),
    FOREIGN KEY (required_provider_role) REFERENCES ref_provider_role(role_code)
);

CREATE TABLE care_plan_goal_dependencies (
    goal_dependency_id INTEGER PRIMARY KEY,
    care_plan_id INTEGER NOT NULL,
    required_service_code VARCHAR(40),
    required_assessment_code VARCHAR(30),
    target_date DATE,
    status VARCHAR(20),
    FOREIGN KEY (care_plan_id) REFERENCES care_plans(care_plan_id),
    FOREIGN KEY (required_service_code) REFERENCES service_catalog(service_code),
    FOREIGN KEY (required_assessment_code) REFERENCES ref_assessment_code(assessment_code)
);
