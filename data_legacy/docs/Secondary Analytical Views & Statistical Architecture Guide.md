# Secondary Analytical Views & Statistical Architecture Guide

This guide addresses two core needs for your longitudinal behavioral health platform:
1. **Secondary Analytical Views** to maximize value from your temporal star schema without overwhelming your daily data generation pipelines.
2. **System Architecture & Design Patterns** to cleanly decouple statistical logic (random walks, ARMA models, state decay) from state storage, data models, and database persistence.

---

## Part 1: Recommended Secondary Analytical Views

Since your primary facts already handle raw daily observations (`fact_observations_mental`) and encounter metrics (`fact_encounters_daily`), secondary views should focus on **temporal aggregation, velocity/decay, risk stratification, and windowing**.

```
                           +-------------------------------------+
                           | Raw Longitudinal Facts & Flow Tables|
                           +------------------+------------------+
                                              |
               +------------------------------+------------------------------+
               |                              |                              |
               v                              v                              v
  +--------------------------+  +--------------------------+  +--------------------------+
  |  1. Velocity & Decay     |  |  2. Trajectory & Cohort  |  |  3. Adherence & Gap      |
  |     Analytical Views     |  |     Analytical Views     |  |     Analytical Views     |
  +--------------------------+  +--------------------------+  +--------------------------+
  | - 7-Day Exponential Decay|  | - Cumulative Trajectory  |  | - Survey Latency Matrix  |
  | - Rapid Volatility Delta |  | - Multi-Scale Concordance|  | - Item Skips & Drop-Off  |
  +--------------------------+  +--------------------------+  +--------------------------+
               |                              |                              |
               +------------------------------+------------------------------+
                                              |
                                              v
                           +-------------------------------------+
                           | Materialized Analytical Marts / SQL |
                           +-------------------------------------+
```

### 1. Velocity & Decay Trajectory Views
* **`vw_focused_reflection_velocity`**: Calculates the rate of change ($\frac{\Delta S}{\Delta t}$) over rolling 3-day, 7-day, and 14-day windows for `focused_reflection_time` and `radical_acceptance_score`. 
  * *Clinical Purpose:* High negative velocity in internal reflection is a primary leading indicator (early warning signal) prior to a Markov boundary shift into `CRITICAL`.
* **`vw_exponential_decay_index`**: Applies exponential smoothing ($\alpha = 0.15$) across longitudinal random walks to isolate true signal trends from daily stochastic noise.

### 2. Multi-Scale Concordance & Discrepancy Views
* **`vw_effort_acceptance_friction_mart`**: Measures daily divergence between `work_hours` (exertion) and `cognitive_flexibility_index` (adaptability).
  * *Calculation:* $Friction = \left| z(\text{work\_hours}) - z(\text{cognitive\_flexibility}) \right|$
* **`vw_item_to_scale_concordance`**: Joins `flow_item_responses` micro-data with `flow_daily_clinical_scores` to identify patients whose raw response latencies spike before their aggregate scale scores worsen.

### 3. State Inertia & Survival Analytical Views
* **`vw_state_inertia_summary`**: Computes median duration (`days_in_previous_state`) per archetype before transitioning from `STABLE` $\to$ `AT_RISK` or `AT_RISK` $\to$ `CRITICAL`.
* **`vw_cox_survival_features`**: Pre-aggregates rolling patient history into fixed feature arrays required for Cox Proportional Hazards or Kaplan-Meier survival curve fitting.

### 4. Behavioral Flow Compliance Views
* **`vw_survey_adherence_gap_analysis`**: Utilizes `flow_survey_cdc_audit` to highlight compliance drop-offs, tracking scheduled vs. actual completion timestamps across device categories (`Mobile_App` vs `Web_Portal`).

---

## Part 2: Separating Statistical Generation Logic

To calculate daily fluctuating values (mood, stress, random walks with decay) cleanly across thousands of records without polluting your data classes or database schema, follow a **Strategy & Pipeline Pattern**.

### Comparison of Architectural Approaches

| Approach | Maintenance & Testing | Performance ($100k+$ records) | Separation of Concerns | Recommended Use Case |
| :--- | :--- | :--- | :--- | :--- |
| **Monolithic Methods inside DTOs/Models** | Poor (High coupling) | Poor (Memory overhead) | Low | Small prototypes only |
| **Database Triggers / Pure SQL** | Moderate (Hard to unit test) | High | Moderate | Post-ingestion transformations |
| **Decoupled Functional Generators** | High (Pure functions) | Very High | High | Numerical math pipelines |
| **Object Strategy Pattern + Generators** | Excellent (Modular) | High (Vectorized/Streaming) | Excellent (Best Practice) | **Production Data Generators** |

---

## Part 3: Python Architecture Implementation

The cleanest enterprise practice decouples the system into three distinct tiers:
1. **Statistical Engines (State & Math):** Pure, deterministic or seed-bounded statistical calculations (e.g., Random Walks, ARMA models).
2. **Domain Entities (Data Containers):** Frozen/slotted DTOs or models containing zero execution logic.
3. **Pipeline Orchestrator:** Streams generated statistics directly into database storage adapters without storing intermediate arrays in memory.

### Clean Strategy Implementation Example

```python
"""
behavioral_stats_engine.py
Decoupled Statistical Processors for Longitudinal Data Generation.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
import numpy as np
from typing import Dict, Any, Generator

# ==========================================
# 1. DOMAIN DATA CONTRACTS (Pure DTOs)
# ==========================================
@dataclass(frozen=True, slots=True)
class DailyObservationDTO:
    user_id: int
    encounter_day: int
    stress_level: float
    focus_score: float
    radical_acceptance_score: float
    cognitive_flexibility_index: float

# ==========================================
# 2. STATISTICAL PROCESSOR STRATEGY INTERFACE
# ==========================================
class IStatisticalProcess(ABC):
    @abstractmethod
    def step(self, previous_val: float, baseline: float) -> float:
        """Calculates step t value based on t-1 and baseline traits."""
        pass

# ==========================================
# 3. CONCRETE STATISTICAL ENGINE IMPLEMENTATIONS
# ==========================================
class BoundedRandomWalkProcess(IStatisticalProcess):
    """Generates mean-reverting bounded random walks for mental metrics."""
    def __init__(self, sigma: float = 3.5, mean_reversion_rate: float = 0.1, min_val: float = 0.0, max_val: float = 100.0):
        self.sigma = sigma
        self.theta = mean_reversion_rate
        self.min_val = min_val
        self.max_val = max_val

    def step(self, previous_val: float, baseline: float) -> float:
        # Ornstein-Uhlenbeck style mean reverting process
        drift = self.theta * (baseline - previous_val)
        noise = np.random.normal(0, self.sigma)
        new_val = previous_val + drift + noise
        return float(np.clip(new_val, self.min_val, self.max_val))

class ExponentialDecayProcess(IStatisticalProcess):
    """Models steady decay under high acute stress scenarios."""
    def __init__(self, decay_rate: float = 0.05, min_val: float = 0.0):
        self.decay_rate = decay_rate
        self.min_val = min_val

    def step(self, previous_val: float, baseline: float) -> float:
        decayed_val = previous_val * (1.0 - self.decay_rate) + np.random.normal(0, 0.5)
        return float(np.clip(decayed_val, self.min_val, 100.0))

# ==========================================
# 4. PATIENT STATE GENERATOR PIPELINE
# ==========================================
class PatientTrajectoryGenerator:
    """Orchestrates generation of statistical data without polluting models."""
    
    def __init__(
        self, 
        stress_process: IStatisticalProcess,
        flexibility_process: IStatisticalProcess
    ):
        self.stress_process = stress_process
        self.flexibility_process = flexibility_process

    def generate_patient_timeline(
        self, 
        user_id: int, 
        days: int, 
        baseline_discipline: float, 
        baseline_flexibility: float
    ) -> Generator[DailyObservationDTO, None, None]:
        
        # Initial states at Day 1 set to baselines
        curr_stress = 100.0 - baseline_discipline
        curr_flexibility = baseline_flexibility
        
        for day in range(1, days + 1):
            curr_stress = self.stress_process.step(curr_stress, 100.0 - baseline_discipline)
            curr_flexibility = self.flexibility_process.step(curr_flexibility, baseline_flexibility)
            
            # Derived metrics
            curr_focus = float(np.clip(baseline_discipline - (curr_stress * 0.3) + np.random.normal(0, 2), 0, 100))
            curr_acceptance = float(np.clip(curr_flexibility + np.random.normal(0, 2), 0, 100))

            yield DailyObservationDTO(
                user_id=user_id,
                encounter_day=day,
                stress_level=round(curr_stress, 2),
                focus_score=round(curr_focus, 2),
                radical_acceptance_score=round(curr_acceptance, 2),
                cognitive_flexibility_index=round(curr_flexibility, 2)
            )
```

---

## Part 4: SQL Implementation for Secondary Views

Below are sample DDL scripts for setting up your secondary analytical views in PostgreSQL or SQLite.

```sql
-- View 1: 7-Day Reflection Velocity & Decay Matrix
CREATE VIEW vw_reflection_decay_velocity AS
SELECT 
    user_id,
    encounter_id,
    date,
    focused_reflection_time,
    LAG(focused_reflection_time, 1) OVER (PARTITION BY user_id ORDER BY date) AS prior_day_reflection,
    ROUND(
        focused_reflection_time - LAG(focused_reflection_time, 1) OVER (PARTITION BY user_id ORDER BY date), 2
    ) AS daily_reflection_delta,
    ROUND(
        AVG(focused_reflection_time) OVER (PARTITION BY user_id ORDER BY date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW), 2
    ) AS rolling_7day_avg_reflection
FROM fact_observations_mental;

-- View 2: Multi-Scale Friction & Stress Concordance
CREATE VIEW vw_friction_concordance AS
SELECT 
    f.user_id,
    f.date,
    f.work_hours,
    m.stress_level,
    m.cognitive_flexibility_index,
    ROUND(ABS(m.stress_level - m.cognitive_flexibility_index), 2) AS stress_flexibility_gap,
    CASE 
        WHEN f.work_hours > 10.0 AND m.cognitive_flexibility_index < 40.0 THEN 'HIGH_BURNOUT_FRICTION'
        WHEN m.stress_level > 75.0 AND m.radical_acceptance_score < 30.0 THEN 'ACUTE_CRISIS_FRICTION'
        ELSE 'BALANCED'
    END AS friction_risk_tier
FROM fact_encounters_daily f
JOIN fact_observations_mental m ON f.encounter_id = m.encounter_id;
```

---

## Key Takeaways & Recommendations

1. **Keep DTOs Dumb:** Do not put statistical formulas inside `@dataclass` or model instance methods. Data objects should strictly act as state containers.
2. **Use Strategy Pattern for Generators:** Abstract math calculations (random walks, ARMA processes, Markov state transitions) into discrete `IStatisticalProcess` classes.
3. **Use SQL Views for Analytical Aggregations:** Avoid calculating rolling averages or windowed velocity metrics at the time of random walk generation. Stream raw daily points into facts and rely on **SQL Views / Materialized Marts** for secondary analytical calculations.