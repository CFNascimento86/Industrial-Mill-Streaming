from __future__ import annotations
import json
from dataclasses import dataclass
from typing import Any

from urllib.error import (
    HTTPError,
    URLError,
)

from urllib.parse import quote
from urllib.request import (
    Request,
    urlopen,
)


class RegistryError(
    RuntimeError
):
    pass


class RegistryContractError(
    RegistryError
):
    pass


@dataclass(
    frozen=True,
    slots=True,
)

class RegisteredAvroContract:
    group_id: str
    artifact_id: str
    version: str

    global_id: int
    content_id: int

    state: str

    schema: dict[
        str,
        Any,
    ]


class ApicurioRegistryClient:

    def __init__(
        self,
        base_url: str,
        *,
        timeout: float = 5.0,
    ) -> None:

        if not base_url.strip():
            raise ValueError(
                "Registry base URL "
                "cannot be empty."
            )

        if timeout <= 0:
            raise ValueError(
                "Registry timeout "
                "must be positive."
            )

        self._base_url = (
            base_url.rstrip("/")
        )

        self._timeout = timeout

    def resolve_avro_schema_by_content_id(
        self,
        content_id: int,
    ) -> dict[str, Any]:

        if (
            isinstance(
                content_id,
                bool,
            )
            or not isinstance(
                content_id,
                int,
            )
            or content_id <= 0
        ):
            raise ValueError(
                "content_id must be "
                "a positive integer."
            )

        schema = self._get_json(
            (
                "/ids/contentIds/"
                f"{content_id}"
            )
        )

        self._validate_avro_record(
            schema
        )

        return schema

    def resolve_avro_contract(
        self,
        *,
        group_id: str,
        artifact_id: str,
        version: str,
    ) -> RegisteredAvroContract:

        group = quote(
            group_id,
            safe="",
        )

        artifact = quote(
            artifact_id,
            safe="",
        )

        version_value = quote(
            version,
            safe="",
        )

        version_path = (
            f"/groups/{group}"
            f"/artifacts/{artifact}"
            f"/versions/{version_value}"
        )

        metadata = self._get_json(
            version_path
        )

        content_id = metadata.get(
            "contentId"
        )

        global_id = metadata.get(
            "globalId"
        )

        state = metadata.get(
            "state"
        )

        if (
            not isinstance(
                content_id,
                int,
            )
            or isinstance(
                content_id,
                bool,
            )
            or content_id <= 0
        ):
            raise RegistryContractError(
                "Invalid contentId."
            )

        if (
            not isinstance(
                global_id,
                int,
            )
            or isinstance(
                global_id,
                bool,
            )
        ):
            raise RegistryContractError(
                "Invalid globalId."
            )

        if state not in {
            "ENABLED",
            "DEPRECATED",
        }:
            raise RegistryContractError(
                "Unsupported artifact "
                f"state '{state}'."
            )

        schema = self._get_json(
            f"{version_path}/content"
        )

        self._validate_avro_record(
            schema
        )

        return RegisteredAvroContract(
            group_id=group_id,
            artifact_id=artifact_id,
            version=version,
            global_id=global_id,
            content_id=content_id,
            state=state,
            schema=schema,
        )

    def _get_json(
        self,
        path: str,
    ) -> dict[str, Any]:

        url = (
            f"{self._base_url}/"
            f"{path.lstrip('/')}"
        )

        request = Request(
            url=url,
            method="GET",
            headers={
                "Accept": (
                    "application/json"
                ),
            },
        )

        try:
            with urlopen(
                request,
                timeout=self._timeout,
            ) as response:
                body = response.read()

        except HTTPError as exc:
            raise RegistryError(
                "Apicurio request failed: "
                f"HTTP {exc.code} "
                f"for GET {url}."
            ) from exc

        except URLError as exc:
            raise RegistryError(
                "Could not reach "
                "Apicurio Registry: "
                f"{exc.reason}"
            ) from exc

        try:
            result = json.loads(
                body.decode(
                    "utf-8"
                )
            )

        except (
            UnicodeDecodeError,
            json.JSONDecodeError,
        ) as exc:
            raise RegistryContractError(
                "Apicurio returned "
                "invalid JSON."
            ) from exc

        if not isinstance(
            result,
            dict,
        ):
            raise RegistryContractError(
                "Registry response must "
                "be a JSON object."
            )

        return result

    @staticmethod
    def _validate_avro_record(
        schema: dict[str, Any],
    ) -> None:

        if (
            schema.get("type")
            != "record"
        ):
            raise RegistryContractError(
                "Expected an Avro "
                "record schema."
            )