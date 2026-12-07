CREATE SCHEMA IF NOT EXISTS analytics;


CREATE OR REPLACE VIEW
    analytics.telemetry_contextualized
AS
SELECT
    -- Telemetry identity
    t.telemetry_id,
    t.variable_id,
    v.logical_name
        AS variable_logical_name,

    -- Industrial hierarchy
    a.asset_id,
    a.logical_name
        AS asset_logical_name,

    p.process_id,
    p.logical_name
        AS process_logical_name,

    -- Technical source
    t.source_id,

    -- Observation
    t.occurred_at,
    t.ingested_at,
    t.value,
    t.quality,
    t.observed_at_source,

    -- Operational Context
    ci.context_instance_id,
    ci.context_definition_id,

    cd.context_logical_name,

    cd.state
        AS context_state,

    ci.scope_type
        AS context_scope_type,

    ci.scope_id
        AS context_scope_id,

    ci.scope_logical_name
        AS context_scope_logical_name,

    ci.valid_from
        AS context_valid_from,

    ci.valid_to
        AS context_valid_to,

    ci.origin
        AS context_origin,

    ci.inference_rule_id,
    ci.inference_rule_version

FROM telemetry.telemetry t

JOIN industrial.variable v
    ON v.variable_id =
       t.variable_id

JOIN industrial.asset a
    ON a.asset_id =
       v.asset_id

JOIN industrial.process p
    ON p.process_id =
       a.process_id

LEFT JOIN context.context_instance ci
    ON (
        (
            ci.scope_type = 'PROCESS'
            AND ci.scope_id =
                p.process_id
        )
        OR
        (
            ci.scope_type = 'ASSET'
            AND ci.scope_id =
                a.asset_id
        )
    )

    -- Intervalo temporal semiaberto:
    -- [valid_from, valid_to)
    AND t.occurred_at >=
        ci.valid_from

    AND (
        ci.valid_to IS NULL
        OR t.occurred_at <
           ci.valid_to
    )

LEFT JOIN context.context_definition cd
    ON cd.context_definition_id =
       ci.context_definition_id;