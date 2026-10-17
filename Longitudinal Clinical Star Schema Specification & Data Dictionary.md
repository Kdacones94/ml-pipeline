# Longitudinal Clinical Star Schema Specification & Data Dictionary

## 1. Executive Summary & Data Mapping

This specification documents the migration from the legacy 10-table "Surrender vs. Effort" pseudo-normalized dataset to the **Longitudinal Clinical Star Schema**. The refactored architecture establishes a $1:N$ temporal relationship ($1,000$ patients over $90$ daily encounters) and transforms subjective framing into standardized, secular clinical metrics suitable for research and machine learning.

### 1.1 Architectural Concept: Behavioral Clinical Flow Tables

In this behavioral health Enterprise Data Warehouse (EDW) context, **Flow Tables** shift from tracking physical/operational movements (e.g., hospital bed transfers or department admissions) to tracking **longitudinal behavioral progression, item-level completion dynamics, clinical score trajectories, and Change-Data-Capture (CDC) state transitions**.

Flow represents the longitudinal progression of patient engagement, raw item-level survey responses, daily score trajectories, and CDC audit states across three primary flow layers:

1. **Item-Response Flow:** Granular item-level interactions capturing raw responses, item completion drop-off, and response latency.

2. **Daily Clinical Score Flow:** Longitudinal daily score ledgers tracking calculated scale scores (e.g., PHQ-9, GAD-7, custom indexes), clinical severity trajectories, and score deltas over time.

3. **CDC Survey Audit Flow:** Change-Data-Capture logs tracking survey administration lifecycles, completion status compliance, scheduled vs. actual completion timestamps, and audit state transitions.

### 1.2 Legacy vs. Refactored Architectural Mapping

| Legacy Feature | Refactored Star Schema | Clinical & Methodological Rationale | 
| ----- | ----- | ----- | 
| **Flat 1:1 Hub-and-Spoke** | **Star Schema (**$1:N$ **Temporal Depth)** | Decouples static user attributes into Dimensions and daily $90$-day observations into Fact and Flow tables. | 
| **Cross-Sectional Snapshot** | $90$**-Day Longitudinal Encounters** | Tracks longitudinal behavioral state shifts and random-walk fluctuations over time. | 
| **Religious Nomenclature** | **Secular Clinical Metrics** | Aligns psychological variables with SNOMED/LOINC behavioral health constructs. | 
| **Deterministic Tautology** | **Stochastic Emergent Outcomes** | Burnout is modeled as a probabilistic hazard event using binomial risk modeling rather than a fixed formula. | 

### 1.3 Secular Variable Mapping

| Original Metric | New Secular Metric | Behavioral Domain | Clinical Definition & Measurement Scale | 
| ----- | ----- | ----- | ----- | 
| `faith_score` | `radical_acceptance_score` | Psychological Adaptability | Capacity to accept realities outside personal control. Continuous ($0.0 - 100.0$). | 
| `prayer_time` | `focused_reflection_time` | Internal Contemplation | Daily minutes dedicated to deep internal reflection/contemplation. Continuous ($0.0 - 120.0$ mins). | 
| `spiritual_practice` | `mindfulness_routine` | Grounding Behavior | Presence of a structured daily grounding/mindfulness routine. Binary ($0$ or $1$). | 
| `surrender_consistency` | `cognitive_flexibility_index` | Mindset Adaptability | Resilience and mental flexibility when encountering friction or obstacles. Continuous ($0.0 - 100.0$). | 

## 2. Final Star Schema Architecture

The database structure consists of 3 **Dimension Tables** (master lookups and patient attributes), 4 **Fact Tables** (encounter logs, clinical observations, Markov state transitions, and stochastic clinical events), and 3 **Behavioral Flow Tables** (item-level responses, daily score trajectories, and survey CDC audit streams).

```
                      +----------------------------+
                      | dim_behavioral_archetypes  |
                      +-------------+--------------+
                                    | 1:N
                                    v
+--------------------------+  +-----+----------------------+
| dim_concept_dictionary   |  | dim_users                  |
+------------+-------------+  +-------------+--------------+
             |                              |
             | 1:N                          | 1:N
             v                              v
+------------+-------------+  +-------------+--------------+
| fact_observations_mental |<-| fact_encounters_daily      |
+--------------------------+  +-------------+--------------+
             |                              |
      +------+------+                +------+------+------------------------+
      | 1:N         | 1:N            | 1:N         | 1:N                     | 1:N
      v             v                v             v                         v
+-----+-------+ +---+----------+ +---+---------+ +-+---------------------+ +---+-------------------+
| fact_state_ | | fact_clini-  | | flow_item_  | | flow_daily_clinical_  | | flow_survey_cdc_audit |
| transitions | | cal_events   | | responses   | | scores                | |                       |
+-------------+ +--------------+ +-------------+ +-----------------------+ +-----------------------+

```

## 3. Comprehensive Data Dictionary

### 3.1 Dimension Tables

#### Table 1: `dim_users`

Master patient dimension capturing demographic baselines and latent psychological capacity.

| Column Name | Data Type | Constraints | Allowed Range / Values | Description | 
| ----- | ----- | ----- | ----- | ----- | 
| `user_id` | `INTEGER` | `PRIMARY KEY` | $1$ to $N$ | Unique surrogate key for each patient. | 
| `name` | `VARCHAR(100)` | `NOT NULL` | String | Anonymized identifier or patient name. | 
| `age` | `INTEGER` | `NOT NULL` | $18 - 85$ | Patient age in years. | 
| `gender` | `VARCHAR(20)` | `NOT NULL` | `Male`, `Female`, `Non-binary` | Self-reported gender identity. | 
| `profession` | `VARCHAR(100)` | `NULLABLE` | String | Current occupation category. | 
| `archetype_id` | `INTEGER` | `FOREIGN KEY` | Key in `dim_behavioral_archetypes` | Assigned baseline behavioral profile identifier. | 
| `baseline_discipline` | `FLOAT` | `NOT NULL` | $0.0 - 100.0$ | Latent drive and goal-directed task completion capacity. | 
| `baseline_flexibility` | `FLOAT` | `NOT NULL` | $0.0 - 100.0$ | Latent capacity for cognitive reframing under stress. | 
| `created_at` | `DATETIME` | `NOT NULL` | ISO 8601 Timestamp | Record creation timestamp. | 

#### Table 2: `dim_behavioral_archetypes`

Standardized cohort profiles categorizing latent baseline trait combinations.

| Column Name | Data Type | Constraints | Allowed Range / Values | Description | 
| ----- | ----- | ----- | ----- | ----- | 
| `archetype_id` | `INTEGER` | `PRIMARY KEY` | $1 - 10$ | Unique archetype identifier. | 
| `archetype_name` | `VARCHAR(50)` | `UNIQUE`, `NOT NULL` | e.g., `High-Drive / Low-Flexibility` | Descriptive label of the personality archetype. | 
| `baseline_drive` | `FLOAT` | `NOT NULL` | $0.0 - 100.0$ | Mean drive/effort baseline metric for this archetype. | 
| `baseline_flexibility` | `FLOAT` | `NOT NULL` | $0.0 - 100.0$ | Mean cognitive flexibility baseline metric for this archetype. | 
| `description` | `TEXT` | `NULLABLE` | Text | Clinical description of cohort characteristics and risk factors. | 

#### Table 3: `dim_concept_dictionary`

Master vocabulary mapping local metrics to standardized LOINC/SNOMED terminology and scale bounds.

| Column Name | Data Type | Constraints | Allowed Range / Values | Description | 
| ----- | ----- | ----- | ----- | ----- | 
| `concept_id` | `INTEGER` | `PRIMARY KEY` | $1$ to $N$ | Unique concept dictionary key. | 
| `concept_code` | `VARCHAR(50)` | `UNIQUE`, `NOT NULL` | e.g., `LOINC:8867-4`, `SNOMED:225018002` | Standardized clinical vocabulary identifier. | 
| `secular_metric_name` | `VARCHAR(50)` | `NOT NULL` | Field name in Fact/Flow tables | Target database column name. | 
| `scale_min` | `FLOAT` | `NOT NULL` | Numerical bound | Minimum valid value for observations. | 
| `scale_max` | `FLOAT` | `NOT NULL` | Numerical bound | Maximum valid value for observations. | 
| `clinical_definition` | `TEXT` | `NOT NULL` | Text | Precise operational definition of the psychological metric. | 

### 3.2 Fact Tables

#### Table 4: `fact_encounters_daily`

Daily transactional log recording operational workplace and screen behavior.

| Column Name | Data Type | Constraints | Allowed Range / Values | Description | 
| ----- | ----- | ----- | ----- | ----- | 
| `encounter_id` | `INTEGER` | `PRIMARY KEY` | $1$ to $N$ | Unique daily encounter identifier. | 
| `user_id` | `INTEGER` | `FOREIGN KEY` | Key in `dim_users` | Patient foreign key reference. | 
| `date` | `DATE` | `NOT NULL` | YYYY-MM-DD | Calendar date of the daily encounter ($1 - 90$). | 
| `work_hours` | `FLOAT` | `NOT NULL` | $0.0 - 16.0$ | Total hours spent working on target date. | 
| `screen_time` | `FLOAT` | `NOT NULL` | $0.0 - 18.0$ | Total digital display exposure time in hours. | 
| `overtime_hours` | `FLOAT` | `NOT NULL` | $0.0 - 8.0$ | Hours worked beyond standard work hours. | 

#### Table 5: `fact_observations_mental`

High-frequency daily mental state observations generated via continuous random walks.

| Column Name | Data Type | Constraints | Allowed Range / Values | Description | 
| ----- | ----- | ----- | ----- | ----- | 
| `observation_id` | `INTEGER` | `PRIMARY KEY` | $1$ to $N$ | Unique observation identifier. | 
| `encounter_id` | `INTEGER` | `FOREIGN KEY` | Key in `fact_encounters_daily` | Direct $1:1$ link to the daily encounter. | 
| `user_id` | `INTEGER` | `FOREIGN KEY` | Key in `dim_users` | Patient foreign key reference. | 
| `stress_level` | `FLOAT` | `NOT NULL` | $0.0 - 100.0$ | Perceived acute stress score. | 
| `focus_score` | `FLOAT` | `NOT NULL` | $0.0 - 100.0$ | Measured cognitive focus and attention span capacity. | 
| `radical_acceptance_score` | `FLOAT` | `NOT NULL` | $0.0 - 100.0$ | Daily score for accepting unchangeable conditions. | 
| `focused_reflection_time` | `FLOAT` | `NOT NULL` | $0.0 - 120.0$ | Total minutes spent in internal reflection/mindfulness. | 
| `cognitive_flexibility_index` | `FLOAT` | `NOT NULL` | $0.0 - 100.0$ | Daily mindset adaptability score when facing friction. | 

#### Table 6: `fact_state_transitions`

Sparse Markov flow table capturing transitions between clinical severity states.

| Column Name | Data Type | Constraints | Allowed Range / Values | Description | 
| ----- | ----- | ----- | ----- | ----- | 
| `transition_id` | `INTEGER` | `PRIMARY KEY` | $1$ to $N$ | Unique transition record identifier. | 
| `user_id` | `INTEGER` | `FOREIGN KEY` | Key in `dim_users` | Patient foreign key reference. | 
| `encounter_id` | `INTEGER` | `FOREIGN KEY` | Key in `fact_encounters_daily` | Encounter where transition occurred. | 
| `previous_state` | `VARCHAR(20)` | `NOT NULL` | `STABLE`, `AT_RISK`, `CRITICAL` | State prior to change (`previous_state` $\neq$ `new_state`). | 
| `new_state` | `VARCHAR(20)` | `NOT NULL` | `STABLE`, `AT_RISK`, `CRITICAL` | State entered upon transition. | 
| `days_in_previous_state` | `INTEGER` | `NOT NULL` | $\ge 1$ | Duration (in days) spent in previous state (state inertia). | 
| `recorded_at` | `DATETIME` | `NOT NULL` | ISO 8601 Timestamp | Precise transition log timestamp. | 

#### Table 7: `fact_clinical_events`

Log of discrete stochastic events (such as severe burnout or decompensation) triggered by hazard probabilities.

| Column Name | Data Type | Constraints | Allowed Range / Values | Description | 
| ----- | ----- | ----- | ----- | ----- | 
| `event_id` | `INTEGER` | `PRIMARY KEY` | $1$ to $N$ | Unique event record key. | 
| `user_id` | `INTEGER` | `FOREIGN KEY` | Key in `dim_users` | Patient foreign key reference. | 
| `encounter_id` | `INTEGER` | `FOREIGN KEY` | Key in `fact_encounters_daily` | Encounter during which event occurred. | 
| `event_type` | `VARCHAR(50)` | `NOT NULL` | `BURNOUT_DECOMPENSATION`, `ACUTE_ANXIETY_SHOCK` | Categorical classification of the clinical event. | 
| `burnout_flag` | `INTEGER` | `NOT NULL` | $0$ or $1$ | Binary indicator ($1 =$ burnout event triggered). | 
| `hazard_ratio` | `FLOAT` | `NOT NULL` | $0.0 - 1.0$ | Instantaneous risk multiplier at the time of event. | 
| `recorded_at` | `DATETIME` | `NOT NULL` | ISO 8601 Timestamp | Timestamp of event log. | 

### 3.3 Behavioral Flow Tables

#### Table 8: `flow_item_responses`

Granular, item-level survey response log capturing micro-interactions, response latency, and question skips.

* **Grain:** One record per question answered per survey instance.

* **Purpose:** Stores raw item responses for Item Response Theory (IRT) analysis, completion drop-off detection, and latency pattern modeling.

| Column Name | Data Type | Constraints | Allowed Range / Values | Description | 
| ----- | ----- | ----- | ----- | ----- | 
| `item_response_id` | `INTEGER` | `PRIMARY KEY` | $1$ to $N$ | Unique surrogate key for each item interaction. | 
| `survey_instance_id` | `INTEGER` | `FOREIGN KEY` | Key in `flow_survey_cdc_audit` | Foreign key referencing the survey session. | 
| `encounter_id` | `INTEGER` | `FOREIGN KEY` | Key in `fact_encounters_daily` | Encounter during which item was answered. | 
| `user_id` | `INTEGER` | `FOREIGN KEY` | Key in `dim_users` | Patient identifier. | 
| `question_id` | `VARCHAR(50)` | `NOT NULL` | e.g., `PHQ9_Q1`, `GAD7_Q4` | Identifier for the instrument item. | 
| `question_presented_dttm` | `DATETIME` | `NOT NULL` | ISO 8601 Timestamp | Precise timestamp when question was rendered. | 
| `response_submitted_dttm` | `DATETIME` | `NOT NULL` | ISO 8601 Timestamp | Precise timestamp when response was registered. | 
| `response_latency_seconds` | `INTEGER` | `NOT NULL` | $\ge 0$ | Duration in seconds between presentation and response. | 
| `raw_response_value` | `VARCHAR(100)` | `NULLABLE` | String / Numeric string | Raw response provided by patient. | 
| `normalized_response_score` | `FLOAT` | `NULLABLE` | Scale-specific numeric score | Quantified item score mapped to numerical scale. | 
| `is_skipped_flag` | `INTEGER` | `NOT NULL` | $0$ or $1$ | Indicator whether item was explicitly skipped ($1 = \text{Skipped}$). | 

#### Table 9: `flow_daily_clinical_scores`

Longitudinal daily score ledger capturing calculated clinical assessment scores and severity movement over time.

* **Grain:** One record per patient per scored questionnaire instrument per day.

* **Purpose:** Enables clinicians and ML models to track score trajectories, recovery velocity, and daily clinical severity shifts.

| Column Name | Data Type | Constraints | Allowed Range / Values | Description | 
| ----- | ----- | ----- | ----- | ----- | 
| `daily_score_flow_id` | `INTEGER` | `PRIMARY KEY` | $1$ to $N$ | Unique primary ledger entry key. | 
| `user_id` | `INTEGER` | `FOREIGN KEY` | Key in `dim_users` | Patient foreign key reference. | 
| `encounter_id` | `INTEGER` | `FOREIGN KEY` | Key in `fact_encounters_daily` | Direct daily encounter reference. | 
| `questionnaire_code` | `VARCHAR(50)` | `NOT NULL` | e.g., `PHQ9`, `GAD7`, `ADHERENCE_INDEX` | Standard code for instrument evaluated. | 
| `assessment_date` | `DATE` | `NOT NULL` | YYYY-MM-DD | Calendar date of score calculation. | 
| `completion_sequence_num` | `INTEGER` | `NOT NULL` | $1 - 90$ | Program sequence day index (e.g., Day 1, Day 2). | 
| `total_raw_score` | `FLOAT` | `NOT NULL` | Instrument dependent | Aggregated score sum across scale items. | 
| `clinical_severity_tier` | `VARCHAR(30)` | `NOT NULL` | `Minimal`, `Mild`, `Moderate`, `Severe` | Clinical categorization based on total score. | 
| `delta_from_baseline_score` | `FLOAT` | `NOT NULL` | Real number | Score change compared to Day 1 baseline ($\text{Score}_t - \text{Score}_0$). | 
| `delta_from_prior_day_score` | `FLOAT` | `NOT NULL` | Real number | Day-over-day score shift ($\text{Score}_t - \text{Score}_{t-1}$). | 
| `is_complete_assessment_flag` | `INTEGER` | `NOT NULL` | $0$ or $1$ | Indicator if all required items were answered ($1 = \text{Complete}$). | 
| `missing_item_count` | `INTEGER` | `NOT NULL` | $\ge 0$ | Count of uncompleted items in instrument. | 

#### Table 10: `flow_survey_cdc_audit`

Change-Data-Capture (CDC) operational log capturing the survey administration lifecycle and temporal compliance audit stream.

* **Grain:** One record per CDC state change or completion event per survey session.

* **Purpose:** Audit tracking of compliance adherence, survey state transitions (Assigned $\to$ In-Progress $\to$ Completed $\to$ Expired), and data updates.

| Column Name | Data Type | Constraints | Allowed Range / Values | Description | 
| ----- | ----- | ----- | ----- | ----- | 
| `cdc_audit_id` | `INTEGER` | `PRIMARY KEY` | $1$ to $N$ | Unique CDC audit record key. | 
| `survey_instance_id` | `INTEGER` | `NOT NULL` | Unique per session | Operational session key. | 
| `user_id` | `INTEGER` | `FOREIGN KEY` | Key in `dim_users` | Patient foreign key reference. | 
| `questionnaire_code` | `VARCHAR(50)` | `NOT NULL` | e.g., `PHQ9`, `GAD7` | Code identifying target instrument. | 
| `cdc_operation_type` | `VARCHAR(10)` | `NOT NULL` | `INSERT`, `UPDATE`, `DELETE` | Database Change-Data-Capture operation type. | 
| `cdc_commit_timestamp` | `DATETIME` | `NOT NULL` | ISO 8601 Timestamp | Database commit timestamp for change event. | 
| `record_version` | `INTEGER` | `NOT NULL` | $\ge 1$ | Incremental version number of session record. | 
| `assigned_date` | `DATE` | `NOT NULL` | YYYY-MM-DD | Date when assessment was assigned to patient. | 
| `scheduled_completion_date` | `DATE` | `NOT NULL` | YYYY-MM-DD | Target deadline for assessment completion. | 
| `actual_completion_dttm` | `DATETIME` | `NULLABLE` | ISO 8601 Timestamp | Precise timestamp when assessment was finished. | 
| `completion_status ` | `VARCHAR(30)` | `NOT NULL` | `Assigned`, `In-Progress`, `Completed`, `Partially_Completed`, `Expired` | Current lifecycle state of survey instance. | 
| `device_type_category` | `VARCHAR(30)` | `NOT NULL` | `Mobile_App`, `Web_Portal`, `Clinical_Tablet` | Client device category used for response input. | 

## 4. Derived Mathematical Metrics & State Rules

### 4.1 Latent Balance Equation

The user's latent psychological balance is dynamically evaluated per daily encounter:

$$
\text{Latent Balance} = \max\left(0, \min\left(100, 100 - \vert{}\text{Work Effort} - \text{Cognitive Flexibility}\vert{}\right)\right)
$$

### 4.2 Clinical State Boundaries

Markov state categorization in `fact_state_transitions` relies on the calculated Latent Balance threshold:

* **`STABLE` State:** $\text{Latent Balance} \ge 60.0$

* **`AT_RISK` State:** $40.0 \le \text{Latent Balance} < 60.0$

* **`CRITICAL` State:** $\text{Latent Balance} < 40.0$

### 4.3 Stochastic Event Hazard

In the `CRITICAL` state, burnout events in `fact_clinical_events` are drawn stochastically from a Binomial distribution:

$$
P(\text{Burnout Event}) = \text{Binomial}\left(1, \max\left(0, \frac{40 - \text{Latent Balance}}{100}\right)\right)
$$