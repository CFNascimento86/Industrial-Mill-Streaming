CREATE SCHEMA IF NOT EXISTS analytics;


CREATE TABLE IF NOT EXISTS analytics.kpi_definition (
    kpi_definition_id UUID PRIMARY KEY,

    logical_name TEXT NOT NULL,

    name TEXT NOT NULL,

    description TEXT,

    calculation_semantics TEXT NOT NULL,

    version TEXT NOT NULL,

    unit TEXT NOT NULL,

    status TEXT NOT NULL,

    CONSTRAINT uq_kpi_definition_version
        UNIQUE (
            logical_name,
            version
        ),

    CONSTRAINT ck_kpi_definition_status
        CHECK (
            status IN (
                'ACTIVE',
                'INACTIVE'
            )
        )
);


CREATE TABLE IF NOT EXISTS analytics.kpi_result (
    kpi_result_id UUID PRIMARY KEY,

    kpi_definition_id UUID NOT NULL
        REFERENCES analytics.kpi_definition(
            kpi_definition_id
        ),

    scope_type TEXT NOT NULL,

    scope_id UUID NOT NULL,

    scope_logical_name TEXT NOT NULL,

    period_start TIMESTAMPTZ NOT NULL,

    period_end TIMESTAMPTZ NOT NULL,

    context_instance_id UUID
        REFERENCES context.context_instance(
            context_instance_id
        ),

    value DOUBLE PRECISION NOT NULL,

    quality TEXT NOT NULL,

    observation_count INTEGER NOT NULL,

    calculated_at TIMESTAMPTZ NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT ck_kpi_result_scope_type
        CHECK (
            scope_type IN (
                'PROCESS',
                'ASSET'
            )
        ),

    CONSTRAINT ck_kpi_result_quality
        CHECK (
            quality IN (
                'GOOD',
                'UNCERTAIN',
                'BAD',
                'UNKNOWN'
            )
        ),

    CONSTRAINT ck_kpi_result_period
        CHECK (
            period_end >= period_start
        ),

    CONSTRAINT ck_kpi_result_observation_count
        CHECK (
            observation_count > 0
        )
);


CREATE INDEX IF NOT EXISTS
    ix_kpi_result_definition_time
ON analytics.kpi_result (
    kpi_definition_id,
    period_start DESC
);


CREATE INDEX IF NOT EXISTS
    ix_kpi_result_context
ON analytics.kpi_result (
    context_instance_id
);


INSERT INTO analytics.kpi_definition (
    kpi_definition_id,
    logical_name,
    name,
    description,
    calculation_semantics,
    version,
    unit,
    status
)
VALUES (
    '8d97a940-77cf-4ae5-bb58-0670ec117501',

    'average_bagasse_moisture',

    'Average Bagasse Moisture',

    'Average bagasse moisture observed during a defined analytical period and qualified by operational context.',

    'Arithmetic mean of bagasse_moisture observations within a closed milling_feed_load_condition context instance. Analytical grain: milling process + context instance + context state + temporal interval.',

    '1.0',

    '%',

    'ACTIVE'
)
ON CONFLICT (
    logical_name,
    version
)
DO NOTHING;