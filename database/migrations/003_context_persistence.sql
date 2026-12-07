CREATE SCHEMA IF NOT EXISTS context;


CREATE TABLE IF NOT EXISTS context.context_definition (
    context_definition_id UUID PRIMARY KEY,

    context_logical_name TEXT NOT NULL,

    state TEXT NOT NULL,

    name TEXT NOT NULL,

    semantic_definition TEXT,

    CONSTRAINT uq_context_definition_identity
        UNIQUE (
            context_logical_name,
            state
        )
);


CREATE TABLE IF NOT EXISTS context.context_instance (
    context_instance_id UUID PRIMARY KEY,

    context_definition_id UUID NOT NULL
        REFERENCES context.context_definition(
            context_definition_id
        ),

    context_logical_name TEXT NOT NULL,

    transition_type TEXT NOT NULL,

    previous_state TEXT,

    scope_type TEXT NOT NULL,

    scope_id UUID NOT NULL,

    scope_logical_name TEXT NOT NULL,

    valid_from TIMESTAMPTZ NOT NULL,

    valid_to TIMESTAMPTZ,

    produced_at TIMESTAMPTZ NOT NULL,

    origin TEXT NOT NULL,

    inference_rule_id TEXT,

    inference_rule_version TEXT,

    closed_by_transition_id UUID,

    CONSTRAINT ck_context_transition_type
        CHECK (
            transition_type IN (
                'ESTABLISHED',
                'CHANGED'
            )
        ),

    CONSTRAINT ck_context_previous_state
        CHECK (
            (
                transition_type = 'ESTABLISHED'
                AND previous_state IS NULL
            )
            OR
            (
                transition_type = 'CHANGED'
                AND previous_state IS NOT NULL
            )
        ),

    CONSTRAINT ck_context_scope_type
        CHECK (
            scope_type IN (
                'PROCESS',
                'ASSET'
            )
        ),

    CONSTRAINT ck_context_origin
        CHECK (
            origin IN (
                'OBSERVED',
                'INFERRED'
            )
        ),

    CONSTRAINT ck_context_inference_rule
        CHECK (
            (
                origin = 'INFERRED'
                AND inference_rule_id IS NOT NULL
                AND inference_rule_version IS NOT NULL
            )
            OR
            (
                origin = 'OBSERVED'
                AND inference_rule_id IS NULL
                AND inference_rule_version IS NULL
            )
        ),

    CONSTRAINT ck_context_temporal_validity
        CHECK (
            valid_to IS NULL
            OR valid_to >= valid_from
        ),

    CONSTRAINT uq_context_closed_by_transition
        UNIQUE (
            closed_by_transition_id
        )
);


CREATE TABLE IF NOT EXISTS context.context_instance_evidence (
    context_instance_id UUID NOT NULL
        REFERENCES context.context_instance(
            context_instance_id
        )
        ON DELETE CASCADE,

    telemetry_id UUID NOT NULL,

    PRIMARY KEY (
        context_instance_id,
        telemetry_id
    )
);


CREATE UNIQUE INDEX IF NOT EXISTS
    uq_context_instance_open_stream
ON context.context_instance (
    context_logical_name,
    scope_type,
    scope_id
)
WHERE valid_to IS NULL;


CREATE INDEX IF NOT EXISTS
    ix_context_instance_scope_time
ON context.context_instance (
    scope_type,
    scope_id,
    valid_from DESC
);


CREATE INDEX IF NOT EXISTS
    ix_context_instance_definition_time
ON context.context_instance (
    context_definition_id,
    valid_from DESC
);


CREATE INDEX IF NOT EXISTS
    ix_context_evidence_telemetry
ON context.context_instance_evidence (
    telemetry_id
);