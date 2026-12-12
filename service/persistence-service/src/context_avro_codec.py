from __future__ import annotations
import json
from io import BytesIO
from typing import Any
from uuid import UUID

from datetime import (
    datetime,
    timezone,
)

from fastavro import (
    parse_schema,
    schemaless_reader,
)

from persistence_service.contract import (
    ContextOrigin,
    ContextScopeType,
    ContextTransition,
    ContextTransitionType,
)


class ContextAvroDecodingError(
    RuntimeError
):
    pass


class ContextTransitionAvroCodec:

    def __init__(
        self,
        schema: dict[str, Any] | str,
    ) -> None:

        if isinstance(
            schema,
            str,
        ):
            schema = json.loads(
                schema
            )

        self._schema = parse_schema(
            schema
        )

    def deserialize(
        self,
        payload: bytes,
    ) -> ContextTransition:

        if not payload:
            raise ContextAvroDecodingError(
                "Context Avro payload "
                "cannot be empty."
            )

        try:
            record = schemaless_reader(
                BytesIO(
                    payload
                ),
                self._schema,
            )

        except Exception as exc:
            raise ContextAvroDecodingError(
                "Could not decode "
                "Operational Context "
                "Avro payload."
            ) from exc

        try:
            return ContextTransition(
                context_transition_id=(
                    self._to_uuid(
                        record[
                            "context_transition_id"
                        ]
                    )
                ),

                context_logical_name=(
                    record[
                        "context_logical_name"
                    ]
                ),

                transition_type=(
                    ContextTransitionType(
                        record[
                            "transition_type"
                        ]
                    )
                ),

                previous_state=(
                    record[
                        "previous_state"
                    ]
                ),

                current_state=(
                    record[
                        "current_state"
                    ]
                ),

                scope_type=(
                    ContextScopeType(
                        record[
                            "scope_type"
                        ]
                    )
                ),

                scope_id=(
                    self._to_uuid(
                        record[
                            "scope_id"
                        ]
                    )
                ),

                scope_logical_name=(
                    record[
                        "scope_logical_name"
                    ]
                ),

                effective_at=(
                    self._to_datetime(
                        record[
                            "effective_at"
                        ]
                    )
                ),

                produced_at=(
                    self._to_datetime(
                        record[
                            "produced_at"
                        ]
                    )
                ),

                origin=(
                    ContextOrigin(
                        record[
                            "origin"
                        ]
                    )
                ),

                evidence_telemetry_ids=tuple(
                    self._to_uuid(
                        telemetry_id
                    )
                    for telemetry_id
                    in record[
                        "evidence_telemetry_ids"
                    ]
                ),

                inference_rule_id=(
                    record[
                        "inference_rule_id"
                    ]
                ),

                inference_rule_version=(
                    record[
                        "inference_rule_version"
                    ]
                ),
            )

        except (
            KeyError,
            TypeError,
            ValueError,
        ) as exc:
            raise ContextAvroDecodingError(
                "Decoded context record "
                "does not satisfy the "
                "Persistence Service "
                "contract."
            ) from exc

    @staticmethod
    def _to_uuid(
        value,
    ) -> UUID:

        if isinstance(
            value,
            UUID,
        ):
            return value

        return UUID(
            str(
                value
            )
        )

    @staticmethod
    def _to_datetime(
        value,
    ) -> datetime:

        if isinstance(
            value,
            datetime,
        ):
            if (
                value.tzinfo
                is None
            ):
                return value.replace(
                    tzinfo=timezone.utc
                )

            return value

        if isinstance(
            value,
            (
                int,
                float,
            ),
        ):
            return datetime.fromtimestamp(
                value / 1000,
                tz=timezone.utc,
            )

        raise TypeError(
            "Unsupported timestamp "
            "representation."
        )