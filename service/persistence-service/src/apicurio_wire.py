from __future__ import annotations
import struct
from dataclasses import dataclass


MAGIC_BYTE = 0x00

_HEADER = struct.Struct(
    ">Bi"
)


class ApicurioWireFormatError(
    ValueError
):
    pass


@dataclass(
    frozen=True,
    slots=True,
)
class ApicurioPayload:
    content_id: int
    payload: bytes


def frame_apicurio_payload(
    *,
    content_id: int,
    payload: bytes,
) -> bytes:

    if (
        isinstance(content_id, bool)
        or not isinstance(
            content_id,
            int,
        )
        or content_id <= 0
    ):
        raise ApicurioWireFormatError(
            "content_id must be "
            "a positive integer."
        )

    if not isinstance(
        payload,
        bytes,
    ):
        raise TypeError(
            "payload must be bytes."
        )

    if not payload:
        raise ApicurioWireFormatError(
            "payload cannot be empty."
        )

    try:
        header = _HEADER.pack(
            MAGIC_BYTE,
            content_id,
        )

    except struct.error as exc:
        raise ApicurioWireFormatError(
            "Invalid Apicurio content_id."
        ) from exc

    return header + payload


def parse_apicurio_payload(
    value: bytes,
) -> ApicurioPayload:

    if not isinstance(
        value,
        bytes,
    ):
        raise TypeError(
            "value must be bytes."
        )

    if len(value) <= _HEADER.size:
        raise ApicurioWireFormatError(
            "Apicurio payload is too short."
        )

    try:
        magic_byte, content_id = (
            _HEADER.unpack(
                value[
                    :_HEADER.size
                ]
            )
        )

    except struct.error as exc:
        raise ApicurioWireFormatError(
            "Could not decode "
            "Apicurio wire header."
        ) from exc

    if magic_byte != MAGIC_BYTE:
        raise ApicurioWireFormatError(
            "Unsupported Apicurio "
            f"magic byte: {magic_byte}."
        )

    if content_id <= 0:
        raise ApicurioWireFormatError(
            "Invalid Apicurio content_id."
        )

    payload = value[
        _HEADER.size:
    ]

    if not payload:
        raise ApicurioWireFormatError(
            "Avro payload cannot be empty."
        )

    return ApicurioPayload(
        content_id=content_id,
        payload=payload,
    )