from __future__ import annotations
from dataclasses import dataclass
from enum import StrEnum
import psycopg

from persistence_service.contract import (
    TelemetryObservation,
)


class TelemetryPersistenceError(
    RuntimeError
):
    pass


class TelemetryIdentityConflictError(
    TelemetryPersistenceError
):
    """
    Mesmo telemetry_id encontrado com
    conteúdo industrial diferente.
    """


class PersistenceOutcome(StrEnum):
    INSERTED = "INSERTED"
    DUPLICATE = "DUPLICATE"


@dataclass(
    frozen=True,
    slots=True,
)
class PersistenceResult:
    outcome: PersistenceOutcome


class PostgresTelemetryRepository:
    """
    Persiste TelemetryObservation de forma
    idempotente.

    Replay da mesma ocorrência:
        DUPLICATE

    Mesmo telemetry_id com conteúdo distinto:
        ERROR
    """

    def __init__(
        self,
        connection: psycopg.Connection,
    ) -> None:
        self._connection = connection

    @classmethod
    def connect(
        cls,
        database_url: str,
    ) -> PostgresTelemetryRepository:

        if not database_url.strip():
            raise ValueError(
                "database_url cannot be empty."
            )

        try:
            connection = psycopg.connect(
                database_url,
            )

        except psycopg.Error as exc:
            raise TelemetryPersistenceError(
                "Could not connect "
                "to PostgreSQL."
            ) from exc

        return cls(
            connection
        )

    def close(
        self,
    ) -> None:
        self._connection.close()

    def persist(
        self,
        observation: TelemetryObservation,
    ) -> PersistenceResult:

        try:
            with (
                self._connection
                .transaction()
            ):
                row = (
                    self._connection
                    .execute(
                        """
                        INSERT INTO
                            telemetry.telemetry (
                                telemetry_id,
                                variable_id,
                                source_id,
                                occurred_at,
                                observed_at_source,
                                ingested_at,
                                value,
                                quality
                            )
                        VALUES (
                            %s,
                            %s,
                            %s,
                            %s,
                            %s,
                            %s,
                            %s,
                            %s
                        )

                        ON CONFLICT (
                            telemetry_id
                        )
                        DO NOTHING

                        RETURNING
                            telemetry_id;
                        """,
                        (
                            observation
                            .telemetry_id,

                            observation
                            .variable_id,

                            observation
                            .source_id,

                            observation
                            .observed_at,

                            observation
                            .observed_at_source
                            .value,

                            observation
                            .ingested_at,

                            observation.value,

                            observation
                            .quality
                            .value,
                        ),
                    )
                    .fetchone()
                )

                if row is not None:
                    return (
                        PersistenceResult(
                            outcome=(
                                PersistenceOutcome
                                .INSERTED
                            )
                        )
                    )

                self._validate_existing(
                    observation
                )

                return PersistenceResult(
                    outcome=(
                        PersistenceOutcome
                        .DUPLICATE
                    )
                )

        except (
            TelemetryIdentityConflictError
        ):
            raise

        except psycopg.Error as exc:
            raise (
                TelemetryPersistenceError(
                    "PostgreSQL telemetry "
                    "persistence failed."
                )
            ) from exc

    def _validate_existing(
        self,
        observation: TelemetryObservation,
    ) -> None:

        row = (
            self._connection
            .execute(
                """
                SELECT
                    variable_id,
                    source_id,
                    occurred_at,
                    observed_at_source,
                    ingested_at,
                    value,
                    quality

                FROM telemetry.telemetry

                WHERE telemetry_id = %s;
                """,
                (
                    observation
                    .telemetry_id,
                ),
            )
            .fetchone()
        )

        if row is None:
            raise (
                TelemetryPersistenceError(
                    "Telemetry disappeared "
                    "during idempotency "
                    "validation."
                )
            )

        (
            variable_id,
            source_id,
            occurred_at,
            observed_at_source,
            ingested_at,
            value,
            quality,
        ) = row

        same = all(
            (
                variable_id
                == observation.variable_id,

                source_id
                == observation.source_id,

                occurred_at
                == observation.observed_at,

                observed_at_source
                == (
                    observation
                    .observed_at_source
                    .value
                ),

                ingested_at
                == observation.ingested_at,

                value
                == observation.value,

                quality
                == observation.quality.value,
            )
        )

        if same:
            return

        raise TelemetryIdentityConflictError(
            "The same telemetry_id "
            "already exists with "
            "different industrial "
            "content."
        )