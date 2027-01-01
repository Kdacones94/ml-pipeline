#!/usr/bin/env python3
"""
Config-driven OLTP generator.
Reads oltp_generation_config.yaml for:
  - n_patients
  - encounters_per_patient
  - observations_per_encounter
  - lookback_days (how far back patient history extends)

Creates oltp_from_config.db and warehouse_extract/ CSVs.
"""

import csv
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
import random

try:
    import yaml
except ImportError:
    raise SystemExit("PyYAML required: pip install pyyaml")

CONFIG_PATH = Path("oltp_generation_config.yaml")
DB_PATH = Path("oltp_from_config.db")
EXTRACT_DIR = Path("warehouse_extract")
EXTRACT_DIR.mkdir(exist_ok=True)

def load_config():
    with open(CONFIG_PATH) as f:
        return yaml.safe_load(f)

def clipped_normal(spec):
    val = random.gauss(spec["mean"], spec["std"])
    return max(spec["min"], min(spec["max"], val))

def uniform(spec):
    return random.uniform(spec["min"], spec["max"])

def weighted_choice(spec):
    return random.choices(spec["choices"], weights=spec.get("weights"), k=1)[0]

def main():
    cfg = load_config()
    random.seed(cfg.get("seed", 42))

    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    conn.executescript(Path("oltp_healthcare_schema.sql").read_text())
    conn.executescript(Path("oltp_supplementary_schema.sql").read_text())
    cur = conn.cursor()

    n_patients = cfg["volumes"]["n_patients"]
    n_providers = cfg["volumes"]["n_providers"]
    enc_per = cfg["volumes"]["encounters_per_patient"]
    obs_per = cfg["volumes"]["observations_per_encounter"]
    lookback = cfg["history"]["lookback_days"]
    spacing = cfg["history"]["encounter_spacing_days"]
    jitter = cfg["history"]["encounter_jitter_days"]
    ref_date = datetime.fromisoformat(cfg["history"]["study_start"])

    # Providers
    for i in range(1, n_providers + 1):
        cur.execute(
            "INSERT INTO providers (provider_id, first_name, last_name, role, specialty) VALUES (?,?,?,?,?)",
            (i, f"Prov{i}", f"Clinician{i}", "Clinician", "Behavioral Health"))

    # Patients
    for i in range(1, n_patients + 1):
        age = random.randint(cfg["patients"]["age"]["min"], cfg["patients"]["age"]["max"])
        dob = (datetime.now() - timedelta(days=age * 365 + random.randint(0, 364))).date().isoformat()
        cur.execute("""
            INSERT INTO patients
            (patient_id, first_name, last_name, date_of_birth, gender,
             current_recovery_status, primary_substance, archetype_code, created_at)
            VALUES (?,?,?,?,?,?,?,?,?)
        """, (
            i, f"First{i}", f"Last{i}", dob,
            weighted_choice(cfg["patients"]["gender"]),
            weighted_choice(cfg["patients"]["recovery_status"]),
            weighted_choice(cfg["patients"]["primary_substance"]),
            weighted_choice(cfg["patients"]["archetype"]),
            datetime.now().isoformat()
        ))

    # Encounters + observations + assessments
    eid = aid = oid = 1
    obs_keys = list(cfg["observations"].keys())

    for pid in range(1, n_patients + 1):
        # Spread encounters backward from reference date within lookback window
        for v in range(enc_per):
            days_ago = lookback - (v * spacing) + random.randint(-jitter, jitter)
            days_ago = max(0, min(lookback, days_ago))
            dt = ref_date - timedelta(days=days_ago)

            cur.execute("""
                INSERT INTO encounters
                (encounter_id, patient_id, provider_id, encounter_datetime,
                 encounter_type, location, status)
                VALUES (?,?,?,?,?,?,?)
            """, (
                eid, pid, random.randint(1, n_providers), dt.isoformat(),
                weighted_choice(cfg["encounters"]["type"]),
                random.choice(cfg["encounters"]["location"]),
                weighted_choice(cfg["encounters"]["status"])
            ))

            # Observations
            chosen = random.sample(obs_keys, min(obs_per, len(obs_keys)))
            for key in chosen:
                val = round(clipped_normal(cfg["observations"][key]), 1)
                cur.execute("""
                    INSERT INTO observations
                    (observation_id, encounter_id, patient_id, concept_code, value_numeric, observed_at)
                    VALUES (?,?,?,?,?,?)
                """, (oid, eid, pid, key.upper(), val, dt.isoformat()))
                oid += 1

            # Assessment
            if random.random() < cfg["volumes"]["assessment_probability"]:
                assess = random.choice(cfg["assessments"]["codes"])
                score = round(uniform(assess["score"]), 1)
                cur.execute("""
                    INSERT INTO assessments
                    (assessment_id, encounter_id, patient_id, assessment_code, administered_at, total_score)
                    VALUES (?,?,?,?,?,?)
                """, (aid, eid, pid, assess["code"], dt.isoformat(), score))
                aid += 1

            eid += 1

    # Life events & relapses
    le_id = re_id = 1
    for pid in range(1, n_patients + 1):
        if random.random() < cfg["volumes"]["life_event_probability"]:
            off = random.randint(cfg["life_events"]["offset_days"]["min"],
                                 cfg["life_events"]["offset_days"]["max"])
            cur.execute("""
                INSERT INTO life_events (life_event_id, patient_id, event_date, event_type, severity)
                VALUES (?,?,?,?,?)
            """, (le_id, pid, (ref_date - timedelta(days=off)).date().isoformat(),
                  random.choice(cfg["life_events"]["types"]),
                  random.randint(1, 5)))
            le_id += 1

        if random.random() < cfg["volumes"]["relapse_event_probability"]:
            off = random.randint(cfg["relapse_events"]["offset_days"]["min"],
                                 cfg["relapse_events"]["offset_days"]["max"])
            cur.execute("""
                INSERT INTO relapse_events
                (relapse_event_id, patient_id, event_datetime, substance, severity, self_reported)
                VALUES (?,?,?,?,?,1)
            """, (re_id, pid, (ref_date - timedelta(days=off)).isoformat(),
                  random.choice(cfg["relapse_events"]["substances"]),
                  weighted_choice(cfg["relapse_events"]["severity"])))
            re_id += 1

    # MAT medications
    med_id = 1
    for pid in range(1, n_patients + 1):
        if random.random() < cfg["volumes"]["mat_medication_probability"]:
            med = random.choice(cfg["medications"]["mat_options"])
            cur.execute("""
                INSERT INTO medications (medication_id, patient_id, medication_name, dose, start_date, is_mat)
                VALUES (?,?,?,?,?,1)
            """, (med_id, pid, med["name"], med["dose"], "2025-06-01"))
            med_id += 1

    conn.commit()

    # Extracts
    def export(sql, name, headers):
        rows = cur.execute(sql).fetchall()
        with open(EXTRACT_DIR / name, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(headers)
            w.writerows(rows)
        print(f"  {name}: {len(rows)} rows")

    print("\nWarehouse extracts:")
    export("SELECT patient_id, first_name, last_name, date_of_birth, gender, current_recovery_status, primary_substance, archetype_code FROM patients",
           "dim_users.csv", ["user_id","first_name","last_name","dob","gender","recovery_status","primary_substance","archetype"])
    export("SELECT encounter_id, patient_id, encounter_datetime, encounter_type, status FROM encounters",
           "fact_encounters.csv", ["encounter_id","user_id","encounter_datetime","encounter_type","status"])
    export("SELECT assessment_id, encounter_id, patient_id, assessment_code, administered_at, total_score FROM assessments",
           "fact_assessments.csv", ["assessment_id","encounter_id","user_id","assessment_code","administered_at","total_score"])
    export("SELECT observation_id, encounter_id, patient_id, concept_code, value_numeric, observed_at FROM observations",
           "fact_observations.csv", ["observation_id","encounter_id","user_id","concept_code","value_numeric","observed_at"])
    export("SELECT relapse_event_id, patient_id, event_datetime, substance, severity FROM relapse_events",
           "fact_relapse_events.csv", ["event_id","user_id","event_datetime","substance","severity"])

    print(f"\nDatabase created: {DB_PATH.resolve()}")
    print(f"Extracts written to: {EXTRACT_DIR.resolve()}")
    conn.close()

if __name__ == "__main__":
    main()
