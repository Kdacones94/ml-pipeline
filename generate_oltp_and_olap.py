#!/usr/bin/env python3
"""
Unified generator that can seed both OLTP and OLAP schemas.
Includes error handling around schema application, data insertion, and extracts.

Usage:
    python generate_oltp_and_olap.py --mode both
    python generate_oltp_and_olap.py --mode oltp
    python generate_oltp_and_olap.py --mode olap
"""

import argparse
import sqlite3
import sys
import traceback
from datetime import datetime, timedelta
from pathlib import Path
import random

try:
    import yaml
except ImportError:
    print("ERROR: PyYAML is required. Install with: pip install pyyaml", file=sys.stderr)
    sys.exit(1)

CONFIG_PATH = Path("oltp_generation_config.yaml")
OLTP_DB = Path("oltp_from_config.db")
WAREHOUSE_DB = Path("warehouse.db")
EXTRACT_DIR = Path("warehouse_extract")
EXTRACT_DIR.mkdir(exist_ok=True)

class SeedingError(Exception):
    """Raised when a seeding step fails."""
    pass

def load_config():
    if not CONFIG_PATH.exists():
        raise SeedingError(f"Config file not found: {CONFIG_PATH}")
    try:
        with open(CONFIG_PATH) as f:
            cfg = yaml.safe_load(f)
        if not cfg:
            raise SeedingError("Config file is empty")
        return cfg
    except yaml.YAMLError as e:
        raise SeedingError(f"Invalid YAML in config: {e}") from e

def clipped_normal(spec):
    try:
        val = random.gauss(spec["mean"], spec["std"])
        return max(spec["min"], min(spec["max"], val))
    except (KeyError, TypeError) as e:
        raise SeedingError(f"Bad observation distribution spec: {spec}") from e

def uniform(spec):
    try:
        return random.uniform(spec["min"], spec["max"])
    except (KeyError, TypeError) as e:
        raise SeedingError(f"Bad uniform spec: {spec}") from e

def weighted_choice(spec):
    try:
        return random.choices(spec["choices"], weights=spec.get("weights"), k=1)[0]
    except (KeyError, IndexError, ValueError) as e:
        raise SeedingError(f"Bad choice spec: {spec}") from e

def apply_sql(conn, path):
    sql_path = Path(path)
    if not sql_path.exists():
        raise SeedingError(f"Schema file not found: {sql_path}")
    try:
        conn.executescript(sql_path.read_text())
    except sqlite3.Error as e:
        raise SeedingError(f"Failed to apply schema {sql_path}: {e}") from e

# ---------------------------------------------------------------------------
# OLTP seeding
# ---------------------------------------------------------------------------
def seed_oltp(cfg):
    print("=== Seeding OLTP ===")
    random.seed(cfg.get("seed", 42))

    try:
        if OLTP_DB.exists():
            OLTP_DB.unlink()
        conn = sqlite3.connect(OLTP_DB)
        conn.execute("PRAGMA foreign_keys = ON;")
    except sqlite3.Error as e:
        raise SeedingError(f"Cannot create OLTP database: {e}") from e

    try:
        apply_sql(conn, "oltp_healthcare_schema.sql")
        apply_sql(conn, "oltp_supplementary_schema.sql")
        apply_sql(conn, "oltp_dependency_tables.sql")
        apply_sql(conn, "oltp_computed_and_process_tables.sql")
        apply_sql(conn, "oltp_study_encounter_tables.sql")
        cur = conn.cursor()

        n_patients = cfg["volumes"]["n_patients"]
        n_providers = cfg["volumes"]["n_providers"]
        enc_per = cfg["volumes"]["encounters_per_patient"]
        obs_per = cfg["volumes"]["observations_per_encounter"]
        lookback = cfg["history"]["lookback_days"]
        spacing = cfg["history"]["encounter_spacing_days"]
        jitter = cfg["history"]["encounter_jitter_days"]
        ref_date = datetime.fromisoformat(cfg["history"]["study_start"])

        for i in range(1, n_providers + 1):
            cur.execute(
                "INSERT INTO providers (provider_id, first_name, last_name, role, specialty) VALUES (?,?,?,?,?)",
                (i, f"Prov{i}", f"Clinician{i}", "Clinician", "Behavioral Health"))

        for i in range(1, n_patients + 1):
            age = random.randint(cfg["patients"]["age"]["min"], cfg["patients"]["age"]["max"])
            dob = (datetime.now() - timedelta(days=age * 365 + random.randint(0, 364))).date().isoformat()
            cur.execute("""
                INSERT INTO patients
                (patient_id, first_name, last_name, date_of_birth, gender,
                 current_recovery_status, primary_substance, archetype_code, created_at)
                VALUES (?,?,?,?,?,?,?,?,?)
            """, (i, f"First{i}", f"Last{i}", dob,
                  weighted_choice(cfg["patients"]["gender"]),
                  weighted_choice(cfg["patients"]["recovery_status"]),
                  weighted_choice(cfg["patients"]["primary_substance"]),
                  weighted_choice(cfg["patients"]["archetype"]),
                  datetime.now().isoformat()))

        eid = aid = oid = 1
        obs_keys = list(cfg["observations"].keys())
        for pid in range(1, n_patients + 1):
            for v in range(enc_per):
                days_ago = max(0, min(lookback, lookback - (v * spacing) + random.randint(-jitter, jitter)))
                dt = ref_date - timedelta(days=days_ago)
                cur.execute("""
                    INSERT INTO encounters
                    (encounter_id, patient_id, provider_id, encounter_datetime,
                     encounter_type, location, status)
                    VALUES (?,?,?,?,?,?,?)
                """, (eid, pid, random.randint(1, n_providers), dt.isoformat(),
                      weighted_choice(cfg["encounters"]["type"]),
                      random.choice(cfg["encounters"]["location"]),
                      weighted_choice(cfg["encounters"]["status"])))

                for key in random.sample(obs_keys, min(obs_per, len(obs_keys))):
                    val = round(clipped_normal(cfg["observations"][key]), 1)
                    cur.execute("""
                        INSERT INTO observations
                        (observation_id, encounter_id, patient_id, concept_code, value_numeric, observed_at)
                        VALUES (?,?,?,?,?,?)
                    """, (oid, eid, pid, key.upper(), val, dt.isoformat()))
                    oid += 1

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

        le_id = re_id = med_id = 1
        for pid in range(1, n_patients + 1):
            if random.random() < cfg["volumes"]["life_event_probability"]:
                off = random.randint(5, 160)
                cur.execute("INSERT INTO life_events (life_event_id, patient_id, event_date, event_type, severity) VALUES (?,?,?,?,?)",
                            (le_id, pid, (ref_date - timedelta(days=off)).date().isoformat(),
                             random.choice(cfg["life_events"]["types"]), random.randint(1, 5)))
                le_id += 1
            if random.random() < cfg["volumes"]["relapse_event_probability"]:
                off = random.randint(10, 170)
                cur.execute("""INSERT INTO relapse_events
                               (relapse_event_id, patient_id, event_datetime, substance, severity, self_reported)
                               VALUES (?,?,?,?,?,1)""",
                            (re_id, pid, (ref_date - timedelta(days=off)).isoformat(),
                             random.choice(cfg["relapse_events"]["substances"]),
                             weighted_choice(cfg["relapse_events"]["severity"])))
                re_id += 1
            if random.random() < cfg["volumes"]["mat_medication_probability"]:
                med = random.choice(cfg["medications"]["mat_options"])
                cur.execute("INSERT INTO medications (medication_id, patient_id, medication_name, dose, start_date, is_mat) VALUES (?,?,?,?,?,1)",
                            (med_id, pid, med["name"], med["dose"], "2025-06-01"))
                med_id += 1

        conn.commit()
        print(f"OLTP database ready: {OLTP_DB}")
    except SeedingError:
        conn.rollback()
        raise
    except sqlite3.Error as e:
        conn.rollback()
        raise SeedingError(f"OLTP insert failed: {e}") from e
    except Exception as e:
        conn.rollback()
        raise SeedingError(f"Unexpected error during OLTP seeding: {e}") from e
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# OLAP / Warehouse seeding
# ---------------------------------------------------------------------------
def seed_olap():
    print("\n=== Seeding OLAP / Warehouse ===")
    if not OLTP_DB.exists():
        raise SeedingError(f"OLTP database not found: {OLTP_DB}. Run OLTP seeding first.")

    try:
        src = sqlite3.connect(OLTP_DB)
        if WAREHOUSE_DB.exists():
            WAREHOUSE_DB.unlink()
        wh = sqlite3.connect(WAREHOUSE_DB)
        wh.execute("PRAGMA foreign_keys = ON;")
        apply_sql(wh, "warehouse_schema.sql")
        wcur = wh.cursor()
        scur = src.cursor()

        users = scur.execute("""
            SELECT patient_id, first_name, last_name, date_of_birth, gender,
                   current_recovery_status, primary_substance, archetype_code
            FROM patients
        """).fetchall()
        if not users:
            raise SeedingError("No patients found in OLTP source")

        for i, row in enumerate(users, 1):
            wcur.execute("""
                INSERT INTO dim_users
                (user_sk, user_id, first_name, last_name, date_of_birth, gender,
                 current_recovery_status, primary_substance, archetype_code)
                VALUES (?,?,?,?,?,?,?,?,?)
            """, (i, *row))

        user_map = {r[1]: r[0] for r in wcur.execute("SELECT user_sk, user_id FROM dim_users")}
        encs = scur.execute(
            "SELECT encounter_id, patient_id, encounter_datetime, encounter_type, status FROM encounters"
        ).fetchall()

        for i, (eid, pid, dt, etype, status) in enumerate(encs, 1):
            wcur.execute("""
                INSERT INTO fact_encounters
                (encounter_sk, user_sk, encounter_datetime, encounter_type, status)
                VALUES (?,?,?,?,?)
            """, (i, user_map.get(pid), dt, etype, status))

        wcur.execute("""
            INSERT INTO cdc_warehouse_load_batch
            (batch_id, source_system, load_started_at, load_completed_at, status,
             rows_extracted, rows_inserted, high_water_mark)
            VALUES (1, 'OLTP', ?, ?, 'Succeeded', ?, ?, 0)
        """, (datetime.now().isoformat(), datetime.now().isoformat(), len(encs), len(encs)))

        wh.commit()
        print(f"Warehouse database ready: {WAREHOUSE_DB}")
        print(f"  dim_users: {len(users)} rows")
        print(f"  fact_encounters: {len(encs)} rows")
    except SeedingError:
        if 'wh' in locals():
            wh.rollback()
        raise
    except sqlite3.Error as e:
        if 'wh' in locals():
            wh.rollback()
        raise SeedingError(f"Warehouse load failed: {e}") from e
    except Exception as e:
        if 'wh' in locals():
            wh.rollback()
        raise SeedingError(f"Unexpected error during OLAP seeding: {e}") from e
    finally:
        if 'src' in locals():
            src.close()
        if 'wh' in locals():
            wh.close()

# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="Seed OLTP and/or OLAP databases")
    parser.add_argument("--mode", choices=["oltp", "olap", "both"], default="both")
    args = parser.parse_args()

    try:
        cfg = load_config()
        if args.mode in ("oltp", "both"):
            seed_oltp(cfg)
        if args.mode in ("olap", "both"):
            seed_olap()
        print("\nDone.")
    except SeedingError as e:
        print(f"\nSEEDING FAILED: {e}", file=sys.stderr)
        traceback.print_exc()
        sys.exit(1)
    except Exception as e:
        print(f"\nUNEXPECTED ERROR: {e}", file=sys.stderr)
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()
