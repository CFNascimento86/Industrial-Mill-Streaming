-- ============================================================================
-- IMS — Analytics Consumer Access
--
-- Responsabilidade:
--   - estabelecer uma fronteira read-only para consumidores analíticos;
--   - permitir acesso somente ao Analytical Read Model;
--   - impedir dependência direta das estruturas internas do IMS.
-- ============================================================================


DO $$
BEGIN

    IF NOT EXISTS (
        SELECT 1
        FROM pg_roles
        WHERE rolname = 'ims_analytics_reader'
    )
    THEN

        CREATE ROLE
            ims_analytics_reader
            NOLOGIN;

    END IF;

END
$$;


GRANT CONNECT
ON DATABASE ims
TO ims_analytics_reader;


GRANT USAGE
ON SCHEMA analytics
TO ims_analytics_reader;


-- Remove qualquer privilégio analítico previamente concedido
-- à role antes de estabelecer explicitamente a superfície pública.

REVOKE ALL
ON ALL TABLES
IN SCHEMA analytics
FROM ims_analytics_reader;


-- Único contrato de leitura autorizado nesta etapa.

GRANT SELECT
ON analytics.kpi_result_read_model
TO ims_analytics_reader;