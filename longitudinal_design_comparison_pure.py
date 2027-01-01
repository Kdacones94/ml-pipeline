#!/usr/bin/env python3
"""
Pure-NumPy comparison of longitudinal window lengths.
No database required — useful for design exploration.

Simulates the same OU + hysteresis + binomial process used in the generator
and reports occupancy, transition density, and event rates.
"""

import numpy as np

WINDOWS = [14, 30, 60, 90, 180]
N_USERS = 500
SEED = 42
THETA_LOW, THETA_HIGH = 40.0, 60.0
DELTA = 2.0

def ou_step(current, baseline, theta, sigma, rng):
    return np.clip(current + theta * (baseline - current) + rng.normal(0, sigma), 0, 100)

def state_hyst(b, prev):
    if prev == 0:  # STABLE
        return 1 if b < THETA_HIGH - DELTA else 0
    if prev == 2:  # CRITICAL
        return 1 if b > THETA_LOW + DELTA else 2
    # AT_RISK
    if b >= THETA_HIGH + DELTA:
        return 0
    if b < THETA_LOW - DELTA:
        return 2
    return 1

def simulate_window(n_days, rng):
    total_days = N_USERS * n_days
    states = np.zeros(total_days, dtype=int)
    transitions = 0
    events = 0
    critical_days = 0
    days_in_prev_sum = 0
    trans_count = 0

    idx = 0
    for u in range(N_USERS):
        # simple baselines
        base_e = rng.normal(60, 15)
        base_f = rng.normal(60, 15)
        e, f = base_e, base_f
        curr = 0
        days_in = 0
        for d in range(n_days):
            e = ou_step(e, base_e, 0.15, 4.0, rng)
            f = ou_step(f, base_f, 0.15, 4.0, rng)
            B = 100 - abs(e - f)
            new = state_hyst(B, curr)
            days_in += 1
            states[idx] = new
            if new == 2:
                critical_days += 1
                p = max(0, (THETA_LOW - B) / 100)
                if rng.random() < p:
                    events += 1
            if new != curr:
                transitions += 1
                days_in_prev_sum += days_in
                trans_count += 1
                curr = new
                days_in = 0
            idx += 1

    occ = np.bincount(states, minlength=3) / total_days
    return {
        "days": n_days,
        "stable_pct": round(occ[0] * 100, 1),
        "at_risk_pct": round(occ[1] * 100, 1),
        "critical_pct": round(occ[2] * 100, 1),
        "transitions": transitions,
        "trans_per_100_days": round(transitions / total_days * 100, 2),
        "events": events,
        "events_per_100_critical": round(events / max(critical_days, 1) * 100, 2),
        "avg_days_in_prev": round(days_in_prev_sum / max(trans_count, 1), 1),
    }

def main():
    rng = np.random.default_rng(SEED)
    results = [simulate_window(w, rng) for w in WINDOWS]

    print("=== Longitudinal Design Comparison (pure simulation) ===")
    print(f"cohort = {N_USERS} users\n")
    header = f"{'Days':>6} {'Stable%':>8} {'AtRisk%':>8} {'Crit%':>7} {'Trans':>7} {'Trans/100d':>11} {'Events':>7} {'Ev/100Crit':>11} {'AvgDays':>8}"
    print(header)
    print("-" * len(header))
    for r in results:
        print(f"{r['days']:6} {r['stable_pct']:8.1f} {r['at_risk_pct']:8.1f} {r['critical_pct']:7.1f} "
              f"{r['transitions']:7} {r['trans_per_100_days']:11.2f} {r['events']:7} "
              f"{r['events_per_100_critical']:11.2f} {r['avg_days_in_prev']:8.1f}")

if __name__ == "__main__":
    main()
