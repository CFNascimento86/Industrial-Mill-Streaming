from __future__ import annotations
from typing import Protocol

from persistence_service.apicurio_wire import (
    parse_apicurio_payload,
)

from persistence_service.avro_codec import (
    TelemetryAvroCodec,
)

from persistence_service.contract import (
    TelemetryObservation,
)


class SchemaResolver(
    Protocol
):
    def resolve_avro_schema_by_content_id(
        self,
        content_id: int,
    ) -> dict:
        ...


class TelemetryMessageDecoder:

    def __init__(
        self,
        *,
        registry_client: SchemaResolver,
    ) -> None:

        self._registry_client = (
            registry_client
        )

        self._codecs: dict[
            int,
            TelemetryAvroCodec,
        ] = {}

    def decode(
        self,
        value: bytes,
    ) -> TelemetryObservation:

        framed = (
            parse_apicurio_payload(
                value
            )
        )

        codec = self._codecs.get(
            framed.content_id
        )

        if codec is None:
            schema = (
                self._registry_client
                .resolve_avro_schema_by_content_id(
                    framed.content_id
                )
            )

            codec = TelemetryAvroCodec(
                schema
            )

            self._codecs[
                framed.content_id
            ] = codec

        return codec.deserialize(
            framed.payload
        )