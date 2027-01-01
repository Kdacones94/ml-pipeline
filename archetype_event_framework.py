#!/usr/bin/env python3
"""
Archetype vulnerability modifiers and life-event impact framework.

Each archetype carries:
- baseline offsets
- transition-matrix bias
- hazard multiplier
- shock sensitivity + recovery rate

Life events apply an immediate latent-balance shock whose size and
recovery speed depend on the user's archetype. Resilience Delta is
recorded for every event.

Can be used standalone or imported into the generators.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Tuple
import numpy as np

@dataclass
class ArchetypeProfile:
    name: str
    baseline_drive: float
    baseline_flexibility: float
    # Multipliers / biases (1.0 = neutral)
    hazard_multiplier: float = 1.0
    shock_sensitivity: float = 1.0          # scales immediate impact
    recovery_rate: float = 0.15             # higher = faster return
    # Additive bias to transition probabilities toward Critical (before renormalization)
    critical_bias: float = 0.0

# Example profiles aligned with the project's 10 archetypes
ARCHETYPE_PROFILES: Dict[int, ArchetypeProfile] = {
    1: ArchetypeProfile("High-Drive / Low-Flexibility", 80, 35, hazard_multiplier=1.4, shock_sensitivity=1.3, recovery_rate=0.08, critical_bias=0.08),
    2: ArchetypeProfile("High-Drive / High-Flexibility", 75, 75, hazard_multiplier=0.8, shock_sensitivity=0.7, recovery_rate=0.22, critical_bias=-0.04),
    3: ArchetypeProfile("Low-Drive / High-Flexibility", 35, 80, hazard_multiplier=0.9, shock_sensitivity=0.8, recovery_rate=0.18, critical_bias=-0.02),
    4: ArchetypeProfile("Balanced Adaptability", 60, 60, hazard_multiplier=1.0, shock_sensitivity=1.0, recovery_rate=0.15, critical_bias=0.0),
    5: ArchetypeProfile("High-Stress / Reactive", 70, 40, hazard_multiplier=1.5, shock_sensitivity=1.4, recovery_rate=0.07, critical_bias=0.10),
    6: ArchetypeProfile("Low-Resilience / Vulnerable", 45, 30, hazard_multiplier=1.6, shock_sensitivity=1.5, recovery_rate=0.06, critical_bias=0.12),
    7: ArchetypeProfile("Moderate-Drive / Stable", 55, 65, hazard_multiplier=0.85, shock_sensitivity=0.75, recovery_rate=0.20, critical_bias=-0.03),
    8: ArchetypeProfile("Overcommitter / High-Risk", 85, 40, hazard_multiplier=1.45, shock_sensitivity=1.35, recovery_rate=0.09, critical_bias=0.09),
    9: ArchetypeProfile("Rigid / Task-Focused", 75, 30, hazard_multiplier=1.3, shock_sensitivity=1.25, recovery_rate=0.08, critical_bias=0.07),
    10: ArchetypeProfile("Fluid / Low-Discipline", 40, 70, hazard_multiplier=1.1, shock_sensitivity=1.1, recovery_rate=0.12, critical_bias=0.02),
}

# Base impact magnitudes (negative = drop in latent balance)
EVENT_BASE_IMPACT = {
    "JOB_LOSS": -18.0,
    "BEREAVEMENT": -22.0,
    "FINANCIAL_SHOCK": -15.0,
    "DIVORCE_SEPARATION": -16.0,
    "MAJOR_RELOCATION": -10.0,
}

@dataclass
class LifeEvent:
    day: int
    event_type: str
    base_impact: float = 0.0

    def __post_init__(self):
        if self.base_impact == 0.0:
            self.base_impact = EVENT_BASE_IMPACT.get(self.event_type, -12.0)


def apply_shock(balance: float, event: LifeEvent, profile: ArchetypeProfile, days_since: int) -> float:
    """Immediate drop scaled by sensitivity, then exponential recovery."""
    immediate = event.base_impact * profile.shock_sensitivity
    recovered = immediate * np.exp(-profile.recovery_rate * days_since)
    return float(np.clip(balance + recovered, 0, 100))


def resilience_delta(pre_balance: float, post_balance: float) -> float:
    """Simple Resilience Delta: post - pre (negative = vulnerability)."""
    return post_balance - pre_balance


def biased_transition_matrix(base_M: np.ndarray, profile: ArchetypeProfile) -> np.ndarray:
    """Add critical_bias to the Critical column and renormalize rows."""
    M = base_M.copy()
    M[:, 2] += profile.critical_bias
    M = np.clip(M, 0.01, None)
    M /= M.sum(axis=1, keepdims=True)
    return M


def adjusted_hazard(p: float, profile: ArchetypeProfile) -> float:
    return float(np.clip(p * profile.hazard_multiplier, 0, 1))


# ---------------------------------------------------------------------------
# Minimal demonstration
# ---------------------------------------------------------------------------
def demo():
    rng = np.random.default_rng(42)
    base_M = np.array([
        [0.85, 0.12, 0.03],
        [0.25, 0.60, 0.15],
        [0.10, 0.30, 0.60],
    ])

    print("Archetype shock & recovery example (Financial Shock on day 30)\n")
    print(f"{'Archetype':<32} {'Pre':>6} {'Imm.':>6} {'+14d':>6} {'Delta':>7}")
    print("-" * 60)

    for aid, prof in list(ARCHETYPE_PROFILES.items())[:5]:
        pre = 65.0
        event = LifeEvent(day=30, event_type="FINANCIAL_SHOCK")
        imm = apply_shock(pre, event, prof, days_since=0)
        later = apply_shock(pre, event, prof, days_since=14)
        delta = resilience_delta(pre, imm)
        print(f"{prof.name:<32} {pre:6.1f} {imm:6.1f} {later:6.1f} {delta:7.1f}")

    print("\nHazard multiplier example (base p=0.20 while Critical):")
    for aid, prof in list(ARCHETYPE_PROFILES.items())[:4]:
        print(f"  {prof.name:<32} adjusted p = {adjusted_hazard(0.20, prof):.3f}")

    print("\nTransition bias example (High-Drive / Low-Flexibility):")
    prof = ARCHETYPE_PROFILES[1]
    print("Base M:\n", np.round(base_M, 3))
    print("Biased M:\n", np.round(biased_transition_matrix(base_M, prof), 3))


if __name__ == "__main__":
    demo()
