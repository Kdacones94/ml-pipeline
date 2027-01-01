#!/usr/bin/env python3
"""
Generate a standard healthcare OLTP dataset (SQLite) and
extract recovery-related rows into warehouse-ready CSVs.

Produces:
  - oltp_standard.db          (full OLTP)
  - warehouse_extract/        (CSV files ready for the star schema)

Run locally:
    python generate_standard_oltp_dataset.py
"""

import csv
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
import random

random.seed(42)
OUT_DIR = Path("warehouse_extract")
OUT_DIR.mkdir(exist_ok=True)
DB = Path("oltp_standard.db")

def main():
    if DB.exists():
        DB.unlink()
    conn = sqlite3.connect(DB)
    conn.executescript(Path("oltp_healthcare_schema.sql").read_text())
    conn.executescript(Path("oltp_supplementary_schema.sql").read_text())
    cur = conn.cursor()

    # Providers
    providers = [
        (1, "Morgan", "Chen", "Physician", "Internal Medicine"),
        (2, "Riley", "Brooks", "Counselor", "Behavioral Health"),
        (3, "Casey", "Nguyen", "Nurse Practitioner", "Primary Care"),
    ]
    cur.executemany("INSERT INTO providers VALUES (?,?,?,?,?)", providers)

    # Patients (standard demographics)
    patients = []
    for i in range(1, 101):
        patients.append((
            i, f"First{i}", f"Last{i}",
            (datetime(1965,1,1) + timedelta(days=random.randint(7000,20000))).date().isoformat(),
            random.choice(["Male","Female","Non-binary"]),
            random.choice(["REMISSION","AT_RISK","RELAPSE_RISK","ACTIVE_USE"]),
            random.choice(["Alcohol","Opioids","Stimulants","Cannabis"]),
            random.choice(["Balanced","High-Drive","Low-Resilience"]),
            datetime.now().isoformat(), None
        ))
    cur.executemany("""INSERT INTO patients
        (patient_id,first_name,last_name,date_of_birth,gender,
         current_recovery_status,primary_substance,archetype_code,created_at,updated_at)
        VALUES (?,?,?,?,?,?,?,?,?,?)""", patients)

    # Encounters + Observations + Assessments (standard clinical pattern)
    eid = aid = 1
    start = datetime(2026,1,1)
    for pid in range(1, 101):
        for visit in range(3):
            dt = start + timedelta(days=visit*30 + random.randint(0,10))
            cur.execute("""INSERT INTO encounters
                (encounter_id,patient_id,provider_id,encounter_datetime,encounter_type,location,status)
                VALUES (?,?,?,?,?,?,?)""",
                (eid, pid, random.choice([1,2,3]), dt.isoformat(), "Office Visit", "Clinic", "Completed"))

            # Standard observations
            for concept, val in [("SYSTOLIC_BP", random.randint(110,150)),
                                 ("HEART_RATE", random.randint(60,100)),
                                 ("WEIGHT_KG", round(random.uniform(55,110),1))]:
                cur.execute("""INSERT INTO observations
                    (observation_id,encounter_id,patient_id,concept_code,value_numeric,observed_at)
                    VALUES (?,?,?,?,?,?)""",
                    (eid*10 + hash(concept)%10, eid, pid, concept, val, dt.isoformat()))

            # Recovery-focused assessment on some visits
            if visit == 0 or random.random() < 0.6:
                code = random.choice(["BARC-10","PHQ-9","GAD-7"])
                score = round(random.uniform(5, 28),1)
                cur.execute("""INSERT INTO assessments
                    (assessment_id,encounter_id,patient_id,assessment_code,administered_at,total_score)
                    VALUES (?,?,?,?,?,?)""",
                    (aid, eid, pid, code, dt.isoformat(), score))
                aid += 1
            eid += 1

    # Diagnoses & Medications (standard)
    for i, pid in enumerate(range(1, 101), 1):
        cur.execute("""INSERT INTO diagnoses
            (diagnosis_id,patient_id,diagnosis_code,diagnosis_description,onset_date,status)
            VALUES (?,?,?,?,?,?)""",
            (i, pid, "F10.20", "Alcohol dependence, uncomplicated", "2025-06-01", "Active"))
        if random.random() < 0.4:
            cur.execute("""INSERT INTO medications
                (medication_id,patient_id,medication_name,dose,start_date,is_mat)
                VALUES (?,?,?,?,?,?)""",
                (i, pid, "Naltrexone", "50 mg", "2025-07-01", 1))

    conn.commit()

    # -------------------------------------------------------------------------
    # Extract recovery-relevant data into warehouse CSVs
    # -------------------------------------------------------------------------
    def export(query, filename, headers):
        rows = cur.execute(query).fetchall()
        with open(OUT_DIR / filename, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(headers)
            w.writerows(rows)
        print(f"  {filename}: {len(rows)} rows")

    print("\nExtracting to warehouse CSVs...")
    export("SELECT patient_id, first_name, last_name, date_of_birth, gender, current_recovery_status, primary_substance, archetype_code FROM patients",
           "dim_users.csv",
           ["user_id","first_name","last_name","dob","gender","recovery_status","primary_substance","archetype"])

    export("""SELECT e.encounter_id, e.patient_id, e.encounter_datetime, e.encounter_type, e.status
              FROM encounters e""",
           "fact_encounters.csv",
           ["encounter_id","user_id","encounter_datetime","encounter_type","status"])

    export("""SELECT a.assessment_id, a.encounter_id, a.patient_id, a.assessment_code, a.administered_at, a.total_score
              FROM assessments a
              WHERE a.assessment_code IN ('BARC-10','MIRC','PHQ-9','GAD-7')""",
           "fact_assessments.csv",
           ["assessment_id","encounter_id","user_id","assessment_code","administered_at","total_score"])

    export("""SELECT r.relapse_event_id, r.patient_id, r.event_datetime, r.substance, r.severity
              FROM relapse_events r""",
           "fact_relapse_events.csv",
           ["event_id","user_id","event_datetime","substance","severity"])

    print(f"\nOLTP database: {DB.resolve()}")
    print(f"Warehouse extracts: {OUT_DIR.resolve()}")
    conn.close()

if __name__ == "__main__":
    main()
