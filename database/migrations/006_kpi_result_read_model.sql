CREATE OR REPLACE VIEW
    analytics.kpi_result_read_model
AS
SELECT
    -- -----------------------------------------------------------------------
    -- KPI Result Identity
    -- -----------------------------------------------------------------------

    kr.kpi_result_id,
    kr.kpi_definition_id,

    -- -----------------------------------------------------------------------
    -- KPI Definition
    -- -----------------------------------------------------------------------

    kd.logical_name
        AS kpi_logical_name,

    kd.name
        AS kpi_name,

    kd.description
        AS kpi_description,

    kd.version
        AS kpi_version,

    kd.unit
        AS kpi_unit,

    kd.calculation_semantics,

    -- -----------------------------------------------------------------------
    -- Analytical Result
    -- -----------------------------------------------------------------------

    kr.value
        AS kpi_value,

    kr.quality
        AS analytical_quality,

    kr.observation_count,

    kr.calculated_at,

    -- -----------------------------------------------------------------------
    -- Industrial Scope
    -- -----------------------------------------------------------------------

    kr.scope_type,

    kr.scope_id,

    kr.scope_logical_name,

    -- -----------------------------------------------------------------------
    -- Temporal Reference
    -- -----------------------------------------------------------------------

    kr.period_start,
    kr.period_end,

    EXTRACT(
        EPOCH FROM (
            kr.period_end
            - kr.period_start
        )
    )
        AS period_duration_seconds,

    -- -----------------------------------------------------------------------
    -- Operational Context
    -- -----------------------------------------------------------------------

    kr.context_instance_id,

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

FROM analytics.kpi_result kr

JOIN analytics.kpi_definition kd
    ON kd.kpi_definition_id =
       kr.kpi_definition_id

LEFT JOIN context.context_instance ci
    ON ci.context_instance_id =
       kr.context_instance_id

LEFT JOIN context.context_definition cd
    ON cd.context_definition_id =
       ci.context_definition_id;