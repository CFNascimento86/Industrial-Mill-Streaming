from __future__ import annotations
from dataclasses import dataclass
from enum import StrEnum
from uuid import uuid4
import psycopg

from persistence_service.contract import (
    ContextOrigin,
    ContextTransition,
    ContextTransitionType,
)


class ContextPersistenceError(
    RuntimeError
):
    pass


class ContextIdentityConflictError(
    ContextPersistenceError
):
    pass


class ContextContinuityError(
    ContextPersistenceError
):
    pass


class ContextPersistenceOutcome(
    StrEnum
):
    INSERTED = "INSERTED"
    DUPLICATE = "DUPLICATE"


@dataclass(
    frozen=True,
    slots=True,
)
class ContextPersistenceResult:
    outcome: ContextPersistenceOutcome


class PostgresContextRepository:

    def __init__(
        self,
        connection: psycopg.Connection,
    ) -> None:
        self._connection = connection

    @classmethod
    def connect(
        cls,
        database_url: str,
    ) -> PostgresContextRepository:

        if not database_url.strip():
            raise ValueError(
                "database_url cannot be empty."
            )

        try:
            connection = psycopg.connect(
                database_url
            )

        except psycopg.Error as exc:
            raise ContextPersistenceError(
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
        transition: ContextTransition,
    ) -> ContextPersistenceResult:

        self._validate_semantics(
            transition
        )

        try:
            with (
                self._connection
                .transaction()
            ):
                existing = (
                    self._find_existing(
                        transition
                    )
                )

                if existing:
                    self._validate_existing(
                        transition
                    )

                    return (
                        ContextPersistenceResult(
                            outcome=(
                                ContextPersistenceOutcome
                                .DUPLICATE
                            )
                        )
                    )

                open_instance = (
                    self._find_open_instance(
                        transition
                    )
                )

                if (
                    transition.transition_type
                    == ContextTransitionType
                    .ESTABLISHED
                ):
                    if (
                        open_instance
                        is not None
                    ):
                        raise (
                            ContextContinuityError(
                                "ESTABLISHED transition "
                                "cannot replace an "
                                "already active context."
                            )
                        )

                else:
                    self._close_previous_instance(
                        transition=transition,
                        open_instance=open_instance,
                    )

                definition_id = (
                    self._resolve_definition(
                        context_logical_name=(
                            transition
                            .context_logical_name
                        ),
                        state=(
                            transition
                            .current_state
                        ),
                    )
                )

                self._insert_instance(
                    transition=transition,
                    context_definition_id=(
                        definition_id
                    ),
                )

                self._insert_evidence(
                    transition
                )

                return (
                    ContextPersistenceResult(
                        outcome=(
                            ContextPersistenceOutcome
                            .INSERTED
                        )
                    )
                )

        except (
            ContextIdentityConflictError,
            ContextContinuityError,
        ):
            raise

        except psycopg.Error as exc:
            raise ContextPersistenceError(
                "PostgreSQL context "
                "persistence failed."
            ) from exc

    @staticmethod
    def _validate_semantics(
        transition: ContextTransition,
    ) -> None:

        if (
            transition.transition_type
            == ContextTransitionType
            .ESTABLISHED
        ):
            if (
                transition.previous_state
                is not None
            ):
                raise ContextContinuityError(
                    "ESTABLISHED transition "
                    "must not contain "
                    "previous_state."
                )

        elif (
            transition.previous_state
            is None
        ):
            raise ContextContinuityError(
                "CHANGED transition requires "
                "previous_state."
            )

        if (
            transition.origin
            == ContextOrigin.INFERRED
        ):
            if (
                not transition
                .inference_rule_id
                or not transition
                .inference_rule_version
            ):
                raise ContextPersistenceError(
                    "INFERRED context requires "
                    "inference rule identity "
                    "and version."
                )

        elif (
            transition.inference_rule_id
            is not None
            or transition
            .inference_rule_version
            is not None
        ):
            raise ContextPersistenceError(
                "OBSERVED context must not "
                "contain inference rule "
                "metadata."
            )

    def _find_existing(
        self,
        transition: ContextTransition,
    ) -> bool:

        row = (
            self._connection
            .execute(
                """
                SELECT 1

                FROM context.context_instance

                WHERE context_instance_id = %s;
                """,
                (
                    transition
                    .context_transition_id,
                ),
            )
            .fetchone()
        )

        return row is not None

    def _validate_existing(
        self,
        transition: ContextTransition,
    ) -> None:

        row = (
            self._connection
            .execute(
                """
                SELECT
                    ci.context_logical_name,
                    ci.transition_type,
                    ci.previous_state,
                    cd.state,
                    ci.scope_type,
                    ci.scope_id,
                    ci.scope_logical_name,
                    ci.valid_from,
                    ci.produced_at,
                    ci.origin,
                    ci.inference_rule_id,
                    ci.inference_rule_version

                FROM context.context_instance ci

                JOIN context.context_definition cd
                    ON cd.context_definition_id =
                       ci.context_definition_id

                WHERE
                    ci.context_instance_id = %s;
                """,
                (
                    transition
                    .context_transition_id,
                ),
            )
            .fetchone()
        )

        if row is None:
            raise ContextPersistenceError(
                "Context instance disappeared "
                "during idempotency validation."
            )

        expected = (
            transition.context_logical_name,
            transition.transition_type.value,
            transition.previous_state,
            transition.current_state,
            transition.scope_type.value,
            transition.scope_id,
            transition.scope_logical_name,
            transition.effective_at,
            transition.produced_at,
            transition.origin.value,
            transition.inference_rule_id,
            transition.inference_rule_version,
        )

        if row != expected:
            raise ContextIdentityConflictError(
                "The same context_transition_id "
                "already exists with different "
                "industrial content."
            )

        evidence_rows = (
            self._connection
            .execute(
                """
                SELECT telemetry_id

                FROM context.context_instance_evidence

                WHERE context_instance_id = %s;
                """,
                (
                    transition
                    .context_transition_id,
                ),
            )
            .fetchall()
        )

        persisted_evidence = {
            row[0]
            for row in evidence_rows
        }

        expected_evidence = set(
            transition
            .evidence_telemetry_ids
        )

        if (
            persisted_evidence
            != expected_evidence
        ):
            raise ContextIdentityConflictError(
                "The same context_transition_id "
                "contains different evidence."
            )

    def _find_open_instance(
        self,
        transition: ContextTransition,
    ):
        return (
            self._connection
            .execute(
                """
                SELECT
                    ci.context_instance_id,
                    cd.state,
                    ci.valid_from

                FROM context.context_instance ci

                JOIN context.context_definition cd
                    ON cd.context_definition_id =
                       ci.context_definition_id

                WHERE
                    ci.context_logical_name = %s
                    AND ci.scope_type = %s
                    AND ci.scope_id = %s
                    AND ci.valid_to IS NULL

                FOR UPDATE OF ci;
                """,
                (
                    transition
                    .context_logical_name,

                    transition
                    .scope_type
                    .value,

                    transition
                    .scope_id,
                ),
            )
            .fetchone()
        )

    def _close_previous_instance(
        self,
        *,
        transition: ContextTransition,
        open_instance,
    ) -> None:

        if open_instance is None:
            raise ContextContinuityError(
                "CHANGED transition requires "
                "an active previous context."
            )

        (
            instance_id,
            persisted_state,
            valid_from,
        ) = open_instance

        if (
            persisted_state
            != transition.previous_state
        ):
            raise ContextContinuityError(
                "CHANGED previous_state does "
                "not match the active context."
            )

        if (
            transition.effective_at
            < valid_from
        ):
            raise ContextContinuityError(
                "Transition effective_at "
                "precedes the active context."
            )

        self._connection.execute(
            """
            UPDATE context.context_instance

            SET
                valid_to = %s,
                closed_by_transition_id = %s

            WHERE context_instance_id = %s;
            """,
            (
                transition.effective_at,

                transition
                .context_transition_id,

                instance_id,
            ),
        )

    def _resolve_definition(
        self,
        *,
        context_logical_name: str,
        state: str,
    ):
        candidate_id = uuid4()

        name = (
            f"{context_logical_name}:"
            f"{state}"
        )

        row = (
            self._connection
            .execute(
                """
                INSERT INTO
                    context.context_definition (
                        context_definition_id,
                        context_logical_name,
                        state,
                        name,
                        semantic_definition
                    )

                VALUES (
                    %s,
                    %s,
                    %s,
                    %s,
                    NULL
                )

                ON CONFLICT (
                    context_logical_name,
                    state
                )
                DO NOTHING

                RETURNING
                    context_definition_id;
                """,
                (
                    candidate_id,
                    context_logical_name,
                    state,
                    name,
                ),
            )
            .fetchone()
        )

        if row is not None:
            return row[0]

        row = (
            self._connection
            .execute(
                """
                SELECT
                    context_definition_id

                FROM context.context_definition

                WHERE
                    context_logical_name = %s
                    AND state = %s;
                """,
                (
                    context_logical_name,
                    state,
                ),
            )
            .fetchone()
        )

        if row is None:
            raise ContextPersistenceError(
                "Could not resolve "
                "context definition."
            )

        return row[0]

    def _insert_instance(
        self,
        *,
        transition: ContextTransition,
        context_definition_id,
    ) -> None:

        self._connection.execute(
            """
            INSERT INTO
                context.context_instance (
                    context_instance_id,
                    context_definition_id,
                    context_logical_name,
                    transition_type,
                    previous_state,
                    scope_type,
                    scope_id,
                    scope_logical_name,
                    valid_from,
                    valid_to,
                    produced_at,
                    origin,
                    inference_rule_id,
                    inference_rule_version,
                    closed_by_transition_id
                )

            VALUES (
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                NULL,
                %s,
                %s,
                %s,
                %s,
                NULL
            );
            """,
            (
                transition
                .context_transition_id,

                context_definition_id,

                transition
                .context_logical_name,

                transition
                .transition_type
                .value,

                transition
                .previous_state,

                transition
                .scope_type
                .value,

                transition
                .scope_id,

                transition
                .scope_logical_name,

                transition
                .effective_at,

                transition
                .produced_at,

                transition
                .origin
                .value,

                transition
                .inference_rule_id,

                transition
                .inference_rule_version,
            ),
        )

    def _insert_evidence(
        self,
        transition: ContextTransition,
    ) -> None:

        for telemetry_id in (
            transition
            .evidence_telemetry_ids
        ):
            self._connection.execute(
                """
                INSERT INTO
                    context.context_instance_evidence (
                        context_instance_id,
                        telemetry_id
                    )

                VALUES (
                    %s,
                    %s
                );
                """,
                (
                    transition
                    .context_transition_id,

                    telemetry_id,
                ),
            )