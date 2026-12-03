-- One row per contract (latest amendment). Re-running this file is safe.
CREATE TABLE IF NOT EXISTS contracts (
    department                TEXT NOT NULL,
    procurement_id            TEXT NOT NULL,
    id                        TEXT NOT NULL,
    reference_number          TEXT,
    vendor_name               TEXT NOT NULL,
    vendor_clean              TEXT,
    vendor_postal_code        TEXT,
    country_of_vendor         TEXT,
    contract_date             DATE NOT NULL,
    fiscal_year               TEXT,
    start_date                DATE,
    end_date                  DATE,
    description               TEXT,
    commodity                 TEXT,
    commodity_code            TEXT,
    economic_object_code      TEXT,
    solicitation_procedure    TEXT,
    is_sole_source            BOOLEAN,
    limited_tendering_reason  TEXT,
    number_of_bids            INTEGER,
    instrument_type           TEXT,
    amendment_no              INTEGER,
    original_value            NUMERIC(16, 2),
    amendment_value           NUMERIC(16, 2),
    total_value               NUMERIC(16, 2) NOT NULL,
    value_growth              NUMERIC(16, 2),
    growth_pct                DOUBLE PRECISION,
    negative_total            BOOLEAN,
    standing_offer_number     TEXT,
    former_public_servant     TEXT,
    reporting_period          TEXT,
    comments                  TEXT,
    loaded_at                 TIMESTAMPTZ DEFAULT now(),
    PRIMARY KEY (department, procurement_id)
);

CREATE INDEX IF NOT EXISTS idx_contracts_vendor ON contracts (vendor_clean);
CREATE INDEX IF NOT EXISTS idx_contracts_fiscal_year ON contracts (fiscal_year);

-- One row per pipeline run, so every load is logged.
CREATE TABLE IF NOT EXISTS pipeline_runs (
    run_id         SERIAL PRIMARY KEY,
    started_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    finished_at    TIMESTAMPTZ,
    source_file    TEXT,
    file_hash      TEXT,
    rows_read      INTEGER,
    rows_rejected  INTEGER,
    rows_loaded    INTEGER,
    rows_added     INTEGER,
    rows_updated   INTEGER,
    status         TEXT,
    message        TEXT
);