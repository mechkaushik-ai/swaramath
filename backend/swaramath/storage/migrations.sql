-- SwaraMath DuckDB schema (SPEC.md "Data flow and contracts"). Idempotent.
CREATE TABLE IF NOT EXISTS songs (
    song_id VARCHAR PRIMARY KEY,
    title VARCHAR,
    duration_s DOUBLE,
    analysis_profile VARCHAR,
    tonic_hz DOUBLE,
    tonic_source VARCHAR,
    tonic_confidence DOUBLE,
    bitmask INTEGER,
    entropy_bits DOUBLE,
    top_raga VARCHAR,
    top_raga_score DOUBLE,
    bpm DOUBLE,
    drift_cv DOUBLE,
    meter INTEGER,
    pcd_12 DOUBLE[12],
    shruti_22 DOUBLE[22],
    schema_version VARCHAR,
    config_hash VARCHAR,
    updated_at TIMESTAMP DEFAULT current_timestamp
);
CREATE TABLE IF NOT EXISTS song_instruments (
    song_id VARCHAR,
    name VARCHAR,
    source VARCHAR,
    mean_confidence DOUBLE,
    coverage DOUBLE
);
CREATE TABLE IF NOT EXISTS song_sections (
    song_id VARCHAR,
    idx INTEGER,
    label VARCHAR,
    start_s DOUBLE,
    end_s DOUBLE,
    bpm DOUBLE,
    entropy_bits DOUBLE,
    dominant_swaras INTEGER[],
    instruments VARCHAR[]
);
CREATE TABLE IF NOT EXISTS raga_catalog (
    kind VARCHAR,  -- raga, melakarta or thaat
    number INTEGER,  -- Melakarta number (melakarta rows)
    name VARCHAR,
    tradition VARCHAR,
    mask INTEGER,
    parent_thaat VARCHAR,
    parent_melakarta INTEGER,
    arohana INTEGER[],
    avarohana INTEGER[],
    vadi INTEGER,
    samvadi INTEGER
);
