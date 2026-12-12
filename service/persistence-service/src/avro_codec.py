from __future__ import annotations
from copy import deepcopy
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
    schemaless_writer,
)

from persistence_service.contract import (
    ObservedAtSource,
    TelemetryObservation,
    TelemetryQuality,
)


class TelemetryAvroContractError(
    ValueError
):
    pass


class TelemetryAvroCodec:

    def __init__(
        self,
        schema: dict[str, Any],
    ) -> None:

        try:
            self._schema = (
                parse_schema(
                    deepcopy(
                        schema
                    )
                )
            )

        except Exception as exc:
            raise TelemetryAvroContractError(
                "Could not parse "
                "Telemetry Avro schema."
            ) from exc

    def serialize(
        self,
        observation: TelemetryObservation,
    ) -> bytes:

        record = {
            "telemetry_id": str(
                observation.telemetry_id
            ),

            "variable_id": str(
                observation.variable_id
            ),

            "variable_logical_name": (
                observation
                .variable_logical_name
            ),

            "source_id": str(
                observation.source_id
            ),

            "source_logical_name": (
                observation
                .source_logical_name
            ),

            "value": (
                observation.value
            ),

            "quality": (
                observation
                .quality
                .value
            ),

            "observed_at": (
                observation
                .observed_at
            ),

            "observed_at_source": (
                observation
                .observed_at_source
                .value
            ),

            "ingested_at": (
                observation
                .ingested_at
            ),
        }

        buffer = BytesIO()

        schemaless_writer(
            buffer,
            self._schema,
            record,
            strict=True,
        )

        return buffer.getvalue()

    def deserialize(
        self,
        payload: bytes,
    ) -> TelemetryObservation:

        if not payload:
            raise TelemetryAvroContractError(
                "Avro payload "
                "cannot be empty."
            )

        try:
            record = (
                schemaless_reader(
                    BytesIO(
                        payload
                    ),
                    self._schema,
                )
            )

        except Exception as exc:
            raise TelemetryAvroContractError(
                "Could not deserialize "
                "TelemetryObservation."
            ) from exc

        return TelemetryObservation(
            telemetry_id=UUID(
                str(
                    record[
                        "telemetry_id"
                    ]
                )
            ),

            variable_id=UUID(
                str(
                    record[
                        "variable_id"
                    ]
                )
            ),

            variable_logical_name=(
                record[
                    "variable_logical_name"
                ]
            ),

            source_id=UUID(
                str(
                    record[
                        "source_id"
                    ]
                )
            ),

            source_logical_name=(
                record[
                    "source_logical_name"
                ]
            ),

            value=float(
                record[
                    "value"
                ]
            ),

            quality=TelemetryQuality(
                record[
                    "quality"
                ]
            ),

            observed_at=(
                _normalize_timestamp(
                    record[
                        "observed_at"
                    ]
                )
            ),

            observed_at_source=(
                ObservedAtSource(
                    record[
                        "observed_at_source"
                    ]
                )
            ),

            ingested_at=(
                _normalize_timestamp(
                    record[
                        "ingested_at"
                    ]
                )
            ),
        )


def _normalize_timestamp(
    value: datetime | int,
) -> datetime:

    if isinstance(
        value,
        datetime,
    ):
        if value.tzinfo is None:
            return value.replace(
                tzinfo=timezone.utc
            )

        return value.astimezone(
            timezone.utc
        )

    if isinstance(
        value,
        int,
    ):
        return datetime.fromtimestamp(
            value / 1000.0,
            tz=timezone.utc,
        )

    raise TelemetryAvroContractError(
        "Unsupported timestamp "
        "representation."
    )