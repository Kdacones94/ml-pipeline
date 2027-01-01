-- Warehouse / OLAP Schema (core analytical tables + CDC)
-- Extend as needed with full star-schema or Clarity-style tables

-- Example dimension and fact placeholders (expand to match your star schema)
CREATE TABLE IF NOT EXISTS dim_users (
    user_sk INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    first_name VARCHAR(50),
    last_name VARCHAR(50),
    date_of_birth DATE,
    gender VARCHAR(20),
    current_recovery_status VARCHAR(30),
    primary_substance VARCHAR(50),
    archetype_code VARCHAR(40)
);

CREATE TABLE IF NOT EXISTS fact_encounters (
    encounter_sk INTEGER PRIMARY KEY,
    user_sk INTEGER,
    encounter_datetime TIMESTAMP,
    encounter_type VARCHAR(60),
    status VARCHAR(20),
    FOREIGN KEY (user_sk) REFERENCES dim_users(user_sk)
);

-- ---------------------------------------------------------------------------
-- CDC (Change Data Capture) — Warehouse / OLAP
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS cdc_warehouse_load_batch (
    batch_id INTEGER PRIMARY KEY,
    source_system VARCHAR(40) NOT NULL DEFAULT 'OLTP',
    load_started_at TIMESTAMP NOT NULL,
    load_completed_at TIMESTAMP,
    status VARCHAR(20),
    rows_extracted INTEGER,
    rows_inserted INTEGER,
    rows_updated INTEGER,
    high_water_mark INTEGER
);

CREATE TABLE IF NOT EXISTS cdc_warehouse_table_delta (
    delta_id INTEGER PRIMARY KEY,
    batch_id INTEGER NOT NULL,
    target_table VARCHAR(60) NOT NULL,
    inserts INTEGER DEFAULT 0,
    updates INTEGER DEFAULT 0,
    deletes INTEGER DEFAULT 0,
    FOREIGN KEY (batch_id) REFERENCES cdc_warehouse_load_batch(batch_id)
);
