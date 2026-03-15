# SQL for Supabase/PostgreSQL - run in SQL editor or migration

HTS_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS hts_codes (
    id SERIAL PRIMARY KEY,
    hts_code VARCHAR(32) UNIQUE NOT NULL,
    description TEXT,
    base_rate NUMERIC(8, 4) NOT NULL DEFAULT 0,
    source VARCHAR(64) DEFAULT 'usitc',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_hts_codes_hts_code ON hts_codes(hts_code);
"""
