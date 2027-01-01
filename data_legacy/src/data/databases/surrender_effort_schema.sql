-- Active: 1789819073908@@127.0.0.1@3306
-- SQL DDL Schema for Surrender vs. Effort -> Success Dataset
-- Compatible with PostgreSQL and SQLite

-- 1. users (Master Table)
CREATE TABLE IF NOT EXISTS users (
    user_id INT PRIMARY KEY,
    name VARCHAR(100),
    age INT,
    gender VARCHAR(20),
    country VARCHAR(100),
    profession VARCHAR(100),
    education_level VARCHAR(50),
    marital_status VARCHAR(50),
    income_level VARCHAR(50),
    health_score NUMERIC(5, 2),
    sleep_hours NUMERIC(4, 2),
    diet_quality NUMERIC(5, 2),
    physical_activity NUMERIC(5, 2),
    spiritual_practice VARCHAR(100),
    personality_type VARCHAR(10),
    introversion_score NUMERIC(5, 2),
    discipline_score NUMERIC(5, 2),
    risk_tolerance NUMERIC(5, 2),
    life_satisfaction NUMERIC(5, 2),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. effort_profile
CREATE TABLE IF NOT EXISTS effort_profile (
    effort_id INT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    daily_work_hours NUMERIC(4, 2),
    weekly_work_hours NUMERIC(5, 2),
    intensity_level NUMERIC(5, 2),
    multitasking_score NUMERIC(5, 2),
    goal_pressure NUMERIC(5, 2),
    deadline_frequency NUMERIC(5, 2),
    overtime_hours NUMERIC(5, 2),
    productivity_score NUMERIC(5, 2),
    learning_hours NUMERIC(5, 2),
    skill_improvement NUMERIC(5, 2),
    repetition_rate NUMERIC(5, 2),
    fatigue_level NUMERIC(5, 2),
    burnout_index NUMERIC(5, 2),
    external_pressure NUMERIC(5, 2),
    competition_level NUMERIC(5, 2),
    time_management_score NUMERIC(5, 2),
    task_completion_rate NUMERIC(5, 2),
    effort_consistency NUMERIC(5, 2),
    CONSTRAINT fk_effort_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

-- 3. surrender_profile
CREATE TABLE IF NOT EXISTS surrender_profile (
    surrender_id INT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    faith_score NUMERIC(5, 2),
    trust_level NUMERIC(5, 2),
    detachment_level NUMERIC(5, 2),
    acceptance_level NUMERIC(5, 2),
    gratitude_score NUMERIC(5, 2),
    mindfulness_score NUMERIC(5, 2),
    prayer_time NUMERIC(5, 2),
    meditation_time NUMERIC(5, 2),
    emotional_release NUMERIC(5, 2),
    control_need NUMERIC(5, 2),
    ego_level NUMERIC(5, 2),
    patience_score NUMERIC(5, 2),
    resilience NUMERIC(5, 2),
    surrender_consistency NUMERIC(5, 2),
    inner_peace NUMERIC(5, 2),
    purpose_alignment NUMERIC(5, 2),
    fear_level NUMERIC(5, 2),
    CONSTRAINT fk_surrender_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

-- 4. mental_state
CREATE TABLE IF NOT EXISTS mental_state (
    mental_id INT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    stress_level NUMERIC(5, 2),
    anxiety_level NUMERIC(5, 2),
    depression_score NUMERIC(5, 2),
    focus_score NUMERIC(5, 2),
    distraction_level NUMERIC(5, 2),
    emotional_stability NUMERIC(5, 2),
    mood_score NUMERIC(5, 2),
    clarity_score NUMERIC(5, 2),
    decision_fatigue NUMERIC(5, 2),
    overthinking_score NUMERIC(5, 2),
    self_doubt NUMERIC(5, 2),
    confidence_level NUMERIC(5, 2),
    calmness NUMERIC(5, 2),
    anger_level NUMERIC(5, 2),
    happiness_index NUMERIC(5, 2),
    mental_energy NUMERIC(5, 2),
    CONSTRAINT fk_mental_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

-- 5. daily_activity_logs
CREATE TABLE IF NOT EXISTS daily_activity_logs (
    log_id INT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    date DATE NOT NULL,
    wake_time VARCHAR(10),
    sleep_time VARCHAR(10),
    work_hours NUMERIC(4, 2),
    deep_work_hours NUMERIC(4, 2),
    break_time NUMERIC(5, 2),
    exercise_time NUMERIC(5, 2),
    screen_time NUMERIC(4, 2),
    social_media_time NUMERIC(4, 2),
    reading_time NUMERIC(5, 2),
    prayer_time NUMERIC(5, 2),
    meditation_time NUMERIC(5, 2),
    journaling BOOLEAN,
    caffeine_intake NUMERIC(5, 2),
    water_intake NUMERIC(5, 2),
    meals_count INT,
    step_count INT,
    productivity_score NUMERIC(5, 2),
    CONSTRAINT fk_daily_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

-- 6. goal_tracking
CREATE TABLE IF NOT EXISTS goal_tracking (
    goal_id INT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    goal_type VARCHAR(50),
    start_date DATE,
    end_date DATE,
    target_value NUMERIC(10, 2),
    achieved_value NUMERIC(10, 2),
    progress_percentage NUMERIC(5, 2),
    consistency_score NUMERIC(5, 2),
    motivation_level NUMERIC(5, 2),
    obstacle_score NUMERIC(5, 2),
    adjustment_count INT,
    clarity_level NUMERIC(5, 2),
    alignment_score NUMERIC(5, 2),
    deadline_pressure NUMERIC(5, 2),
    external_support NUMERIC(5, 2),
    internal_drive NUMERIC(5, 2),
    success_flag INT CHECK (success_flag IN (0, 1)),
    CONSTRAINT fk_goal_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

-- 7. life_events
CREATE TABLE IF NOT EXISTS life_events (
    event_id INT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    event_type VARCHAR(100),
    event_date DATE,
    impact_score NUMERIC(5, 2),
    emotional_impact NUMERIC(5, 2),
    financial_impact NUMERIC(5, 2),
    stress_impact NUMERIC(5, 2),
    recovery_time NUMERIC(6, 2),
    support_received NUMERIC(5, 2),
    lesson_learned NUMERIC(5, 2),
    adaptation_score NUMERIC(5, 2),
    resilience_score NUMERIC(5, 2),
    mindset_shift NUMERIC(5, 2),
    behavioral_change NUMERIC(5, 2),
    risk_taken NUMERIC(5, 2),
    outcome_effect NUMERIC(5, 2),
    long_term_effect NUMERIC(5, 2),
    CONSTRAINT fk_event_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

-- 8. performance_outcome (Primary ML Target Table)
CREATE TABLE IF NOT EXISTS performance_outcome (
    outcome_id INT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    period VARCHAR(50),
    effort_score NUMERIC(5, 2),
    surrender_score NUMERIC(5, 2),
    balance_index NUMERIC(5, 2),
    success_score NUMERIC(5, 2),
    failure_score NUMERIC(5, 2),
    productivity NUMERIC(5, 2),
    creativity NUMERIC(5, 2),
    leadership NUMERIC(5, 2),
    financial_growth NUMERIC(5, 2),
    career_growth NUMERIC(5, 2),
    relationship_score NUMERIC(5, 2),
    health_improvement NUMERIC(5, 2),
    happiness_score NUMERIC(5, 2),
    burnout_flag INT CHECK (burnout_flag IN (0, 1)),
    success_label INT CHECK (success_label IN (0, 1)),
    CONSTRAINT fk_outcome_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

-- 9. behavior_patterns
CREATE TABLE IF NOT EXISTS behavior_patterns (
    behavior_id INT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    habit_strength NUMERIC(5, 2),
    habit_consistency NUMERIC(5, 2),
    procrastination_score NUMERIC(5, 2),
    discipline_score NUMERIC(5, 2),
    addiction_score NUMERIC(5, 2),
    distraction_pattern VARCHAR(50),
    focus_pattern VARCHAR(50),
    stress_pattern VARCHAR(50),
    coping_style VARCHAR(50),
    decision_style VARCHAR(50),
    thinking_style VARCHAR(50),
    learning_style VARCHAR(50),
    risk_behavior VARCHAR(50),
    emotional_pattern VARCHAR(50),
    social_pattern VARCHAR(50),
    growth_pattern VARCHAR(50),
    stability_index NUMERIC(5, 2),
    CONSTRAINT fk_behavior_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

-- 10. environment_factors
CREATE TABLE IF NOT EXISTS environment_factors (
    env_id INT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    work_environment VARCHAR(50),
    noise_level NUMERIC(5, 2),
    family_support NUMERIC(5, 2),
    peer_influence NUMERIC(5, 2),
    financial_pressure NUMERIC(5, 2),
    job_security NUMERIC(5, 2),
    work_life_balance NUMERIC(5, 2),
    social_pressure NUMERIC(5, 2),
    cultural_factor VARCHAR(100),
    digital_exposure NUMERIC(5, 2),
    internet_usage NUMERIC(5, 2),
    community_support NUMERIC(5, 2),
    mentor_presence NUMERIC(5, 2),
    competition_level NUMERIC(5, 2),
    opportunity_index NUMERIC(5, 2),
    stress_triggers VARCHAR(100),
    growth_opportunities VARCHAR(100),
    CONSTRAINT fk_env_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);
