#!/usr/bin/env python3
"""
Compare longitudinal window lengths on the behavioral generator.

Runs a reduced cohort under several study lengths and reports:
- State occupancy proportions
- Transition rate (transitions per 100 person-days)
- Burnout event rate (events per 100 person-days in Critical)
- Average days-in-previous-state

Usage:
    python longitudinal_design_comparison.py
"""

import sqlite3
from pathlib import Path
import numpy as np

# Re-use the generator
from behavioral_generator import generate, ARCHETYPES

WINDOWS = [14, 30, 60, 90, 180]
N_USERS = 200          # smaller cohort for speed
SEED = 42

def run_window(n_days: int, db_path: Path) -> dict:
    if db_path.exists():
        db_path.unlink()
    generate(N_USERS, n_days, SEED, db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    total_days = N_USERS * n_days

    # State occupancy from observations + transitions is approximate;
    # we reconstruct from the daily latent balance for accuracy
    rows = cur.execute("""
        SELECT latent_balance FROM fact_observations_mental
    """).fetchall()
    balances = np.array([r[0] for r in rows])
    stable = np.mean(balances >= 60)
    at_risk = np.mean((balances >= 40) & (balances < 60))
    critical = np.mean(balances < 40)

    n_trans = cur.execute("SELECT COUNT(*) FROM fact_state_transitions").fetchone()[0]
    n_events = cur.execute("SELECT COUNT(*) FROM fact_clinical_events").fetchone()[0]

    # Person-days in Critical (approximate from balance)
    critical_days = int(critical * total_days)
    event_rate_per_100_critical = (n_events / max(critical_days, 1)) * 100
    trans_rate_per_100 = (n_trans / total_days) * 100

    avg_days = cur.execute(
        "SELECT AVG(days_in_previous_state) FROM fact_state_transitions"
    ).fetchone()[0] or 0.0

    conn.close()
    return {
        "days": n_days,
        "stable_pct": round(stable * 100, 1),
        "at_risk_pct": round(at_risk * 100, 1),
        "critical_pct": round(critical * 100, 1),
        "transitions": n_trans,
        "trans_per_100_days": round(trans_rate_per_100, 2),
        "events": n_events,
        "events_per_100_critical_days": round(event_rate_per_100_critical, 2),
        "avg_days_in_prev": round(avg_days, 1),
    }


def main():
    results = []
    for w in WINDOWS:
        print(f"Running {w}-day window...")
        db = Path(f"design_comp_{w}d.db")
        results.append(run_window(w, db))

    print("\n=== Longitudinal Design Comparison ===")
    print(f"(cohort = {N_USERS} users, seed = {SEED})\n")
    header = f"{'Days':>6} {'Stable%':>8} {'AtRisk%':>8} {'Crit%':>7} {'Trans':>7} {'Trans/100d':>11} {'Events':>7} {'Ev/100Crit':>11} {'AvgDays':>8}"
    print(header)
    print("-" * len(header))
    for r in results:
        print(f"{r['days']:6} {r['stable_pct']:8.1f} {r['at_risk_pct']:8.1f} {r['critical_pct']:7.1f} "
              f"{r['transitions']:7} {r['trans_per_100_days']:11.2f} {r['events']:7} "
              f"{r['events_per_100_critical_days']:11.2f} {r['avg_days_in_prev']:8.1f}")

    print("\nInterpretation notes:")
    print("- Shorter windows (14-30d) yield fewer transitions and almost no events.")
    print("- 90d is the first length that reliably produces both transitions and events.")
    print("- 180d increases event counts and average dwell time but roughly doubles burden.")


if __name__ == "__main__":
    main()
