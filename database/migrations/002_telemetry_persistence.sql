CREATE SCHEMA IF NOT EXISTS telemetry;

CREATE TABLE IF NOT EXISTS telemetry.telemetry (
    telemetry_id UUID PRIMARY KEY,

    variable_id UUID NOT NULL
        REFERENCES industrial.variable(variable_id),

    source_id UUID NOT NULL
        REFERENCES industrial.source(source_id),

    occurred_at TIMESTAMPTZ NOT NULL,

    observed_at_source TEXT NOT NULL,

    ingested_at TIMESTAMPTZ NOT NULL,

    value DOUBLE PRECISION NOT NULL,

    quality TEXT NOT NULL,

    CONSTRAINT ck_telemetry_observed_at_source
        CHECK (
            observed_at_source IN (
                'SOURCE',
                'ACQUISITION'
            )
        ),

    CONSTRAINT ck_telemetry_quality
        CHECK (
            quality IN (
                'GOOD',
                'UNCERTAIN',
                'BAD',
                'UNKNOWN'
            )
        )
);


CREATE INDEX IF NOT EXISTS
    ix_telemetry_variable_occurred_at
ON telemetry.telemetry (
    variable_id,
    occurred_at DESC
);