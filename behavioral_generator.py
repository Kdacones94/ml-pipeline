#!/usr/bin/env python3
"""
Behavioral Generator for the Longitudinal Clinical Star Schema.

Produces 1,000 users × 90 days of archetype-conditioned mean-reverting
trajectories, latent balance, hysteresis states, sparse transitions,
and binomial burnout events. Writes SQLite and runs integrity checks.

Usage:
    python behavioral_generator.py [--users 1000] [--days 90] [--seed 42] [--db output.db]
"""

import argparse
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
ARCHETYPES = [
    (1, "High-Drive / Low-Flexibility", 80.0, 35.0),
    (2, "High-Drive / High-Flexibility", 75.0, 75.0),
    (3, "Low-Drive / High-Flexibility", 35.0, 80.0),
    (4, "Balanced Adaptability", 60.0, 60.0),
    (5, "High-Stress / Reactive", 70.0, 40.0),
    (6, "Low-Resilience / Vulnerable", 45.0, 30.0),
    (7, "Moderate-Drive / Stable", 55.0, 65.0),
    (8, "Overcommitter / High-Risk", 85.0, 40.0),
    (9, "Rigid / Task-Focused", 75.0, 30.0),
    (10, "Fluid / Low-Discipline", 40.0, 70.0),
]

THETA_LOW = 40.0
THETA_HIGH = 60.0
HYSTERESIS_DELTA = 2.0  # half-width of band

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def ou_step(current: float, baseline: float, theta: float, sigma: float, rng: np.random.Generator) -> float:
    """One step of a mean-reverting (Ornstein–Uhlenbeck) process, clipped to [0, 100]."""
    noise = rng.normal(0, sigma)
    next_val = current + theta * (baseline - current) + noise
    return float(np.clip(next_val, 0.0, 100.0))


def state_with_hysteresis(b: float, prev_state: str) -> str:
    """Map latent balance to Stable / At-Risk / Critical with hysteresis."""
    if prev_state == "REMISSION":
        if b < THETA_HIGH - HYSTERESIS_DELTA:
            return "AT_RISK" if b >= THETA_LOW else "RELAPSE_RISK"
        return "REMISSION"
    if prev_state == "RELAPSE_RISK":
        if b > THETA_LOW + HYSTERESIS_DELTA:
            return "AT_RISK" if b < THETA_HIGH else "REMISSION"
        return "RELAPSE_RISK"
    # AT_RISK or initial
    if b >= THETA_HIGH + HYSTERESIS_DELTA:
        return "REMISSION"
    if b < THETA_LOW - HYSTERESIS_DELTA:
        return "RELAPSE_RISK"
    return "AT_RISK"


def burnout_prob(b: float) -> float:
    return max(0.0, (THETA_LOW - b) / 100.0)


# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------
SCHEMA = """
CREATE TABLE IF NOT EXISTS dim_behavioral_archetypes (
    archetype_id INTEGER PRIMARY KEY,
    archetype_name TEXT NOT NULL,
    baseline_drive REAL NOT NULL,
    baseline_flexibility REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_users (
    user_id INTEGER PRIMARY KEY,
    age INTEGER NOT NULL,
    gender TEXT NOT NULL,
    baseline_discipline REAL NOT NULL,
    baseline_flexibility REAL NOT NULL,
    mindfulness_routine INTEGER NOT NULL,
    archetype_id INTEGER NOT NULL,
    FOREIGN KEY (archetype_id) REFERENCES dim_behavioral_archetypes(archetype_id)
);

CREATE TABLE IF NOT EXISTS fact_encounters_daily (
    encounter_id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    encounter_date TEXT NOT NULL,
    work_hours REAL NOT NULL,
    screen_time REAL NOT NULL,
    FOREIGN KEY (user_id) REFERENCES dim_users(user_id)
);

CREATE TABLE IF NOT EXISTS fact_observations_mental (
    observation_id INTEGER PRIMARY KEY,
    encounter_id INTEGER NOT NULL UNIQUE,
    user_id INTEGER NOT NULL,
    stress_level REAL NOT NULL,
    focus_score REAL NOT NULL,
    radical_acceptance_score REAL NOT NULL,
    focused_reflection_time REAL NOT NULL,
    cognitive_flexibility_index REAL NOT NULL,
    recovery_balance REAL NOT NULL,
    FOREIGN KEY (encounter_id) REFERENCES fact_encounters_daily(encounter_id),
    FOREIGN KEY (user_id) REFERENCES dim_users(user_id)
);

CREATE TABLE IF NOT EXISTS fact_state_transitions (
    transition_id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    encounter_id INTEGER NOT NULL,
    previous_state TEXT NOT NULL,
    new_state TEXT NOT NULL,
    days_in_previous_state INTEGER NOT NULL,
    FOREIGN KEY (user_id) REFERENCES dim_users(user_id),
    FOREIGN KEY (encounter_id) REFERENCES fact_encounters_daily(encounter_id)
);

CREATE TABLE IF NOT EXISTS fact_clinical_events (
    event_id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    encounter_id INTEGER NOT NULL,
    event_type TEXT NOT NULL,
    hazard_ratio REAL NOT NULL,
    FOREIGN KEY (user_id) REFERENCES dim_users(user_id),
    FOREIGN KEY (encounter_id) REFERENCES fact_encounters_daily(encounter_id)
);
"""

# ---------------------------------------------------------------------------
# Main generation
# ---------------------------------------------------------------------------
def generate(n_users: int, n_days: int, seed: int, db_path: Path) -> None:
    rng = np.random.default_rng(seed)
    start_date = datetime(2026, 1, 1)

    conn = sqlite3.connect(db_path)
    conn.executescript(SCHEMA)
    cur = conn.cursor()

    # Archetypes
    cur.executemany(
        "INSERT INTO dim_behavioral_archetypes VALUES (?, ?, ?, ?)",
        ARCHETYPES,
    )

    encounter_id = 1
    observation_id = 1
    transition_id = 1
    event_id = 1

    for user_id in range(1, n_users + 1):
        arch = ARCHETYPES[int(rng.integers(0, len(ARCHETYPES)))]
        archetype_id, _, base_drive, base_flex = arch

        # User-level baselines (slight individual variation)
        baseline_discipline = float(np.clip(rng.normal(base_drive, 5), 0, 100))
        baseline_flexibility = float(np.clip(rng.normal(base_flex, 5), 0, 100))
        age = int(rng.integers(18, 75))
        gender = rng.choice(["Male", "Female", "Non-binary"], p=[0.48, 0.48, 0.04])
        mindfulness = int(rng.random() < 0.45)

        cur.execute(
            "INSERT INTO dim_users VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user_id, age, gender, baseline_discipline, baseline_flexibility, mindfulness, archetype_id),
        )

        # Initial latent values
        effort = baseline_discipline
        flexibility = baseline_flexibility
        current_state = "REMISSION"
        days_in_state = 0

        for day in range(n_days):
            # Mean-reverting steps
            effort = ou_step(effort, baseline_discipline, theta=0.15, sigma=4.0, rng=rng)
            flexibility = ou_step(flexibility, baseline_flexibility, theta=0.15, sigma=4.0, rng=rng)

            # Derived metrics
            focus_score = float(np.clip(effort + rng.normal(0, 2), 0, 100))
            radical_acceptance = float(np.clip(flexibility + rng.normal(0, 2), 0, 100))
            stress_level = float(np.clip(100 - focus_score + rng.normal(0, 3), 0, 100))
            cognitive_flexibility = radical_acceptance  # simplified mapping
            reflection_time = float(np.clip(radical_acceptance * 0.6 + rng.normal(0, 5), 0, 120))
            work_hours = float(np.clip(6 + baseline_discipline / 20 + rng.normal(0, 1.2), 0, 16))
            screen_time = float(np.clip(rng.normal(5, 1.5), 0, 18))

            B = 100.0 - abs(focus_score - radical_acceptance)

            # State with hysteresis
            new_state = state_with_hysteresis(B, current_state)
            days_in_state += 1

            encounter_date = (start_date + timedelta(days=day)).date().isoformat()

            # Encounter
            cur.execute(
                "INSERT INTO fact_encounters_daily VALUES (?, ?, ?, ?, ?)",
                (encounter_id, user_id, encounter_date, work_hours, screen_time),
            )

            # Observation
            cur.execute(
                """INSERT INTO fact_observations_mental
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    observation_id,
                    encounter_id,
                    user_id,
                    stress_level,
                    focus_score,
                    radical_acceptance,
                    reflection_time,
                    cognitive_flexibility,
                    B,
                ),
            )

            # Transition (only on change)
            if new_state != current_state:
                cur.execute(
                    """INSERT INTO fact_state_transitions
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (transition_id, user_id, encounter_id, current_state, new_state, days_in_state),
                )
                transition_id += 1
                current_state = new_state
                days_in_state = 0

            # Binomial burnout only in Critical
            if current_state == "RELAPSE_RISK":
                p = burnout_prob(B)
                if rng.random() < p:
                    cur.execute(
                        "INSERT INTO fact_clinical_events VALUES (?, ?, ?, ?, ?)",
                        (event_id, user_id, encounter_id, "RELAPSE", p),
                    )
                    event_id += 1

            encounter_id += 1
            observation_id += 1

        if user_id % 100 == 0:
            print(f"  generated user {user_id}/{n_users}")

    conn.commit()

    # Integrity checks
    print("\n=== Integrity Checks ===")
    checks = [
        ("users", n_users, "SELECT COUNT(*) FROM dim_users"),
        ("encounters", n_users * n_days, "SELECT COUNT(*) FROM fact_encounters_daily"),
        ("observations", n_users * n_days, "SELECT COUNT(*) FROM fact_observations_mental"),
        ("orphan encounters", 0, "SELECT COUNT(*) FROM fact_encounters_daily e LEFT JOIN dim_users u ON e.user_id = u.user_id WHERE u.user_id IS NULL"),
        ("orphan observations", 0, "SELECT COUNT(*) FROM fact_observations_mental o LEFT JOIN fact_encounters_daily e ON o.encounter_id = e.encounter_id WHERE e.encounter_id IS NULL"),
        ("pseudo-transitions", 0, "SELECT COUNT(*) FROM fact_state_transitions WHERE previous_state = new_state"),
        ("score bounds (focus)", 0, "SELECT COUNT(*) FROM fact_observations_mental WHERE focus_score < 0 OR focus_score > 100"),
    ]
    all_pass = True
    for name, expected, sql in checks:
        actual = cur.execute(sql).fetchone()[0]
        status = "PASS" if actual == expected else "FAIL"
        if status == "FAIL":
            all_pass = False
        print(f"  {name:25} expected={expected:6} actual={actual:6}  {status}")

    n_trans = cur.execute("SELECT COUNT(*) FROM fact_state_transitions").fetchone()[0]
    n_events = cur.execute("SELECT COUNT(*) FROM fact_clinical_events").fetchone()[0]
    print(f"\n  transitions recorded: {n_trans}")
    print(f"  burnout events:       {n_events}")
    print(f"\nOverall: {'ALL CHECKS PASSED' if all_pass else 'SOME CHECKS FAILED'}")

    conn.close()
    print(f"\nDatabase written to: {db_path}")


def main():
    parser = argparse.ArgumentParser(description="Behavioral star-schema generator")
    parser.add_argument("--users", type=int, default=1000)
    parser.add_argument("--days", type=int, default=90)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--db", type=str, default="behavioral_star_schema.db")
    args = parser.parse_args()

    db_path = Path(args.db)
    if db_path.exists():
        db_path.unlink()

    print(f"Generating {args.users} users × {args.days} days (seed={args.seed})...")
    generate(args.users, args.days, args.seed, db_path)


if __name__ == "__main__":
    main()
