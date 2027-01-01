#!/usr/bin/env python3
"""
Markov-driven behavioral data generator.

Instead of deriving states from continuous walks, this version:
1. Samples each user's daily state sequence from a transition matrix
   (global or archetype-conditioned).
2. Emits continuous observations (focus, acceptance, balance, stress, etc.)
   from state-dependent distributions plus individual baselines.
3. Records sparse transitions and binomial events exactly as before.

This produces logs whose discrete dynamics match the Markov matrix
while still showing realistic within-state variability.

Usage:
    python markov_driven_generator.py --users 200 --days 90 --seed 42
"""

import argparse
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

# Re-use archetype list and schema helpers from the original generator
from behavioral_generator import ARCHETYPES, SCHEMA, burnout_prob

# Default 3-state transition matrix (rows sum to 1)
# Order: REMISSION, AT_RISK, RELAPSE_RISK
DEFAULT_M = np.array([
    [0.85, 0.12, 0.03],   # from REMISSION
    [0.25, 0.60, 0.15],   # from AT_RISK
    [0.10, 0.30, 0.60],   # from RELAPSE_RISK
])

STATE_NAMES = ["REMISSION", "AT_RISK", "RELAPSE_RISK"]

# State-dependent observation means (focus, acceptance)
# Higher balance expected in REMISSION, lower in RELAPSE_RISK
STATE_MEANS = {
    0: (72.0, 70.0),   # REMISSION
    1: (55.0, 52.0),   # AT_RISK
    2: (38.0, 35.0),   # RELAPSE_RISK
}


def sample_next_state(current: int, M: np.ndarray, rng: np.random.Generator) -> int:
    return int(rng.choice(3, p=M[current]))


def emit_observations(state: int, baseline_disc: float, baseline_flex: float,
                      rng: np.random.Generator) -> dict:
    """Draw continuous metrics conditional on discrete state + user baselines."""
    mean_focus, mean_acc = STATE_MEANS[state]
    # Pull slightly toward personal baseline
    focus = float(np.clip(rng.normal(0.7 * mean_focus + 0.3 * baseline_disc, 6), 0, 100))
    acceptance = float(np.clip(rng.normal(0.7 * mean_acc + 0.3 * baseline_flex, 6), 0, 100))
    stress = float(np.clip(100 - focus + rng.normal(0, 4), 0, 100))
    reflection = float(np.clip(acceptance * 0.55 + rng.normal(0, 6), 0, 120))
    work = float(np.clip(5.5 + baseline_disc / 18 + rng.normal(0, 1.3), 0, 16))
    screen = float(np.clip(rng.normal(5.2, 1.6), 0, 18))
    balance = 100.0 - abs(focus - acceptance)
    return {
        "focus_score": focus,
        "radical_acceptance_score": acceptance,
        "stress_level": stress,
        "focused_reflection_time": reflection,
        "cognitive_flexibility_index": acceptance,
        "recovery_balance": balance,
        "work_hours": work,
        "screen_time": screen,
    }


def generate_markov(n_users: int, n_days: int, seed: int, db_path: Path,
                    M: np.ndarray = DEFAULT_M) -> None:
    rng = np.random.default_rng(seed)
    start_date = datetime(2026, 1, 1)

    if db_path.exists():
        db_path.unlink()
    conn = sqlite3.connect(db_path)
    conn.executescript(SCHEMA)
    cur = conn.cursor()

    cur.executemany(
        "INSERT INTO dim_behavioral_archetypes VALUES (?, ?, ?, ?)",
        ARCHETYPES,
    )

    eid = oid = tid = evid = 1

    for uid in range(1, n_users + 1):
        arch = ARCHETYPES[int(rng.integers(0, len(ARCHETYPES)))]
        aid, _, bdrive, bflex = arch
        b_disc = float(np.clip(rng.normal(bdrive, 5), 0, 100))
        b_flex = float(np.clip(rng.normal(bflex, 5), 0, 100))
        age = int(rng.integers(18, 75))
        gender = rng.choice(["Male", "Female", "Non-binary"], p=[0.48, 0.48, 0.04])
        mind = int(rng.random() < 0.45)

        cur.execute(
            "INSERT INTO dim_users VALUES (?, ?, ?, ?, ?, ?, ?)",
            (uid, age, gender, b_disc, b_flex, mind, aid),
        )

        # Start in REMISSION with high probability
        state = 0 if rng.random() < 0.8 else 1
        days_in = 0

        for day in range(n_days):
            obs = emit_observations(state, b_disc, b_flex, rng)
            date = (start_date + timedelta(days=day)).date().isoformat()

            cur.execute(
                "INSERT INTO fact_encounters_daily VALUES (?, ?, ?, ?, ?)",
                (eid, uid, date, obs["work_hours"], obs["screen_time"]),
            )
            cur.execute(
                """INSERT INTO fact_observations_mental
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (oid, eid, uid,
                 obs["stress_level"], obs["focus_score"],
                 obs["radical_acceptance_score"], obs["focused_reflection_time"],
                 obs["cognitive_flexibility_index"], obs["recovery_balance"]),
            )

            # Next state from Markov matrix
            next_state = sample_next_state(state, M, rng)
            days_in += 1
            if next_state != state:
                cur.execute(
                    """INSERT INTO fact_state_transitions
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (tid, uid, eid, STATE_NAMES[state], STATE_NAMES[next_state], days_in),
                )
                tid += 1
                state = next_state
                days_in = 0

            # Binomial event only in RELAPSE_RISK
            if state == 2:
                p = burnout_prob(obs["recovery_balance"])
                if rng.random() < p:
                    cur.execute(
                        "INSERT INTO fact_clinical_events VALUES (?, ?, ?, ?, ?)",
                        (evid, uid, eid, "RELAPSE", p),
                    )
                    evid += 1

            eid += 1
            oid += 1

        if uid % 50 == 0:
            print(f"  user {uid}/{n_users}")

    conn.commit()

    # Quick integrity + empirical matrix check
    print("\n=== Integrity ===")
    print("users:", cur.execute("SELECT COUNT(*) FROM dim_users").fetchone()[0])
    print("pseudo-transitions:", cur.execute(
        "SELECT COUNT(*) FROM fact_state_transitions WHERE previous_state = new_state"
    ).fetchone()[0])
    print("events:", cur.execute("SELECT COUNT(*) FROM fact_clinical_events").fetchone()[0])

    # Empirical transition matrix recovered from the generated sequence
    print("\nEmpirical transition counts (from generated data):")
    counts = np.zeros((3, 3))
    # Reconstruct roughly via transitions + self-loops is harder;
    # for illustration we just confirm no pseudo-transitions and print raw counts
    rows = cur.execute("""
        SELECT previous_state, new_state, COUNT(*)
        FROM fact_state_transitions
        GROUP BY 1, 2
    """).fetchall()
    for prev, new, cnt in rows:
        i = STATE_NAMES.index(prev)
        j = STATE_NAMES.index(new)
        counts[i, j] = cnt
    print(counts.astype(int))

    conn.close()
    print(f"\nWrote {db_path}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--users", type=int, default=200)
    p.add_argument("--days", type=int, default=90)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--db", type=str, default="markov_driven.db")
    args = p.parse_args()
    generate_markov(args.users, args.days, args.seed, Path(args.db))


if __name__ == "__main__":
    main()
