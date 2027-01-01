#!/usr/bin/env python3
"""
Seed the OLTP healthcare database with realistic sample data.

Creates oltp_healthcare.db and populates:
- Reference / lookup tables
- Patients, providers
- Encounters, assessments, recovery capital scores
- Diagnoses, medications, life events, relapse events
- Studies, subjects, visits, assessments
- Workflows and a few instances
- Computed summary rows

Usage:
    python seed_oltp_database.py
"""

import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
import random

DB_PATH = Path("oltp_healthcare.db")
random.seed(42)

def run_sql_file(conn, path):
    sql = Path(path).read_text()
    conn.executescript(sql)

def main():
    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")

    # Apply schemas in order
    print("Applying schemas...")
    run_sql_file(conn, "oltp_healthcare_schema.sql")
    run_sql_file(conn, "oltp_supplementary_schema.sql")
    run_sql_file(conn, "oltp_dependency_tables.sql")
    run_sql_file(conn, "oltp_computed_and_process_tables.sql")
    run_sql_file(conn, "oltp_study_encounter_tables.sql")

    cur = conn.cursor()

    # -------------------------------------------------------------------------
    # Providers
    # -------------------------------------------------------------------------
    providers = [
        (1, "Alex", "Rivera", "Physician", "Addiction Medicine"),
        (2, "Jordan", "Lee", "Counselor", "Substance Use"),
        (3, "Sam", "Patel", "Peer Specialist", "Recovery Support"),
        (4, "Taylor", "Nguyen", "Case Manager", "Care Coordination"),
    ]
    cur.executemany(
        "INSERT INTO providers VALUES (?, ?, ?, ?, ?)",
        providers,
    )

    # -------------------------------------------------------------------------
    # Patients
    # -------------------------------------------------------------------------
    statuses = ["REMISSION", "AT_RISK", "RELAPSE_RISK", "ACTIVE_USE"]
    substances = ["Alcohol", "Opioids", "Stimulants", "Cannabis", "Polysubstance"]
    archetypes = ["High-Drive / Low-Flexibility", "Balanced Adaptability", "Low-Resilience / Vulnerable"]

    patients = []
    for i in range(1, 51):
        patients.append((
            i,
            f"Patient{i}",
            f"Last{i}",
            (datetime(1970, 1, 1) + timedelta(days=random.randint(8000, 18000))).date().isoformat(),
            random.choice(["Male", "Female", "Non-binary"]),
            random.choice(statuses),
            random.choice(substances),
            random.choice(archetypes),
            datetime.now().isoformat(),
            None,
        ))
    cur.executemany(
        """INSERT INTO patients
           (patient_id, first_name, last_name, date_of_birth, gender,
            current_recovery_status, primary_substance, archetype_code,
            created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        patients,
    )

    # -------------------------------------------------------------------------
    # Encounters + Assessments + Recovery Capital
    # -------------------------------------------------------------------------
    encounter_id = 1
    assessment_id = 1
    capital_id = 1
    start = datetime(2026, 1, 1)

    for pid in range(1, 51):
        for day_offset in [0, 30, 60, 90]:
            enc_dt = start + timedelta(days=day_offset + random.randint(0, 5))
            cur.execute(
                """INSERT INTO encounters
                   (encounter_id, patient_id, provider_id, encounter_datetime,
                    encounter_type, location, status)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (encounter_id, pid, random.choice([1, 2, 3, 4]),
                 enc_dt.isoformat(), "Office Visit", "Clinic", "Completed"),
            )

            # Assessment
            code = random.choice(["BARC-10", "MIRC", "PHQ-9"])
            total = round(random.uniform(20, 55), 1)
            cur.execute(
                """INSERT INTO assessments
                   (assessment_id, encounter_id, patient_id, assessment_code,
                    administered_at, total_score)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (assessment_id, encounter_id, pid, code, enc_dt.isoformat(), total),
            )

            # Recovery capital scores
            p = round(random.uniform(10, 25), 1)
            s = round(random.uniform(8, 22), 1)
            ph = round(random.uniform(10, 24), 1)
            c = round(random.uniform(9, 23), 1)
            total_cap = round(p + s + ph + c, 1)
            cur.execute(
                """INSERT INTO recovery_capital_scores
                   (capital_score_id, assessment_id, patient_id,
                    personal_capital, social_capital, physical_capital,
                    cultural_capital, total_recovery_capital, scored_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (capital_id, assessment_id, pid, p, s, ph, c, total_cap, enc_dt.isoformat()),
            )

            encounter_id += 1
            assessment_id += 1
            capital_id += 1

    # -------------------------------------------------------------------------
    # Life events and a few relapse events
    # -------------------------------------------------------------------------
    life_types = ["JOB_LOSS", "BEREAVEMENT", "FINANCIAL_SHOCK", "DIVORCE_SEPARATION"]
    for i, pid in enumerate(random.sample(range(1, 51), 15), start=1):
        cur.execute(
            """INSERT INTO life_events
               (life_event_id, patient_id, event_date, event_type, severity)
               VALUES (?, ?, ?, ?, ?)""",
            (i, pid, (start + timedelta(days=random.randint(10, 80))).date().isoformat(),
             random.choice(life_types), random.randint(1, 5)),
        )

    for i, pid in enumerate(random.sample(range(1, 51), 8), start=1):
        cur.execute(
            """INSERT INTO relapse_events
               (relapse_event_id, patient_id, event_datetime, substance, severity, self_reported)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (i, pid, (start + timedelta(days=random.randint(20, 85))).isoformat(),
             random.choice(substances), random.choice(["Mild", "Moderate", "Severe"]), 1),
        )

    # -------------------------------------------------------------------------
    # Studies
    # -------------------------------------------------------------------------
    cur.execute(
        """INSERT INTO studies
           (study_id, study_code, study_name, start_date, status)
           VALUES (1, 'RECOVERY-2026', 'Longitudinal Recovery Capital Study', '2026-01-01', 'Active')"""
    )
    for pid in range(1, 21):
        cur.execute(
            """INSERT INTO study_subjects
               (subject_id, study_id, patient_id, enrollment_date, subject_status)
               VALUES (?, 1, ?, '2026-01-15', 'Active')""",
            (pid, pid),
        )
        cur.execute(
            """INSERT INTO study_visits
               (visit_id, subject_id, visit_code, scheduled_date, actual_date, visit_status)
               VALUES (?, ?, 'Baseline', '2026-01-20', '2026-01-22', 'Completed')""",
            (pid, pid),
        )

    # -------------------------------------------------------------------------
    # Simple workflow definition + one instance
    # -------------------------------------------------------------------------
    cur.execute(
        """INSERT INTO workflow_definitions
           (workflow_id, workflow_code, workflow_name, is_active)
           VALUES (1, 'INTAKE', 'New Patient Intake', 1)"""
    )
    cur.execute(
        """INSERT INTO workflow_steps
           (step_id, workflow_id, step_sequence, step_name)
           VALUES (1, 1, 1, 'Complete Recovery Capital Assessment')"""
    )
    cur.execute(
        """INSERT INTO workflow_instances
           (instance_id, workflow_id, patient_id, started_at, status)
           VALUES (1, 1, 1, '2026-01-10', 'Completed')"""
    )

    # -------------------------------------------------------------------------
    # Patient recovery summary (latest capital for first 20 patients)
    # -------------------------------------------------------------------------
    for pid in range(1, 21):
        cur.execute(
            """INSERT INTO patient_recovery_summary
               (summary_id, patient_id, current_total_capital, current_recovery_balance,
                current_state, last_assessment_date, refreshed_at)
               VALUES (?, ?, ?, ?, ?, '2026-04-01', ?)""",
            (pid, pid,
             round(random.uniform(40, 90), 1),
             round(random.uniform(35, 85), 1),
             random.choice(["REMISSION", "AT_RISK", "RELAPSE_RISK"]),
             datetime.now().isoformat()),
        )

    conn.commit()

    # Quick counts
    print("\n=== Seed complete ===")
    for table in ["patients", "providers", "encounters", "assessments",
                  "recovery_capital_scores", "life_events", "relapse_events",
                  "studies", "study_subjects", "study_visits",
                  "workflow_definitions", "patient_recovery_summary"]:
        count = cur.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"  {table:30} {count:5} rows")

    conn.close()
    print(f"\nDatabase written to: {DB_PATH.resolve()}")

if __name__ == "__main__":
    main()
