from __future__ import annotations
from dataclasses import dataclass
from uuid import UUID
import psycopg


class ProcessIdentityResolutionError(
    RuntimeError
):
    pass


@dataclass(
    frozen=True,
    slots=True,
)
class ProcessIdentity:
    process_id: UUID
    logical_name: str


def resolve_process_identity(
    *,
    database_url: str,
    logical_name: str,
    connect_timeout: int = 5,
) -> ProcessIdentity:

    query = """
        SELECT
            process_id,
            logical_name

        FROM industrial.process

        WHERE
            logical_name = %s
            AND status = 'active';
    """

    try:
        with psycopg.connect(
            database_url,
            connect_timeout=(
                connect_timeout
            ),
        ) as connection:

            row = connection.execute(
                query,
                (
                    logical_name,
                ),
            ).fetchone()

    except psycopg.Error as exc:
        raise (
            ProcessIdentityResolutionError(
                "Could not resolve "
                "industrial process "
                "identity."
            )
        ) from exc

    if row is None:
        raise (
            ProcessIdentityResolutionError(
                "Active industrial process "
                f"'{logical_name}' "
                "was not found."
            )
        )

    return ProcessIdentity(
        process_id=UUID(
            str(
                row[0]
            )
        ),
        logical_name=str(
            row[1]
        ),
    )