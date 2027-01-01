-- Basic CDC Tables for OLTP and OLAP
-- Run against the respective databases

-- =========================
-- OLTP CDC
-- =========================
CREATE TABLE IF NOT EXISTS cdc_oltp_change_log (
    change_id INTEGER PRIMARY KEY,
    table_name VARCHAR(60) NOT NULL,
    operation VARCHAR(10) NOT NULL,          -- INSERT / UPDATE / DELETE
    primary_key_value VARCHAR(100) NOT NULL,
    changed_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    changed_by VARCHAR(60),
    old_values TEXT,                         -- JSON
    new_values TEXT                          -- JSON
);

CREATE TABLE IF NOT EXISTS cdc_oltp_high_water_mark (
    table_name VARCHAR(60) PRIMARY KEY,
    last_change_id INTEGER NOT NULL,
    last_extracted_at TIMESTAMP
);

-- =========================
-- OLAP / Warehouse CDC
-- =========================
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
