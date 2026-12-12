from __future__ import annotations
import time
from collections.abc import Callable
from typing import Any
from confluent_kafka import Consumer

from persistence_service.contract import (
    ContextTransition,
)


class KafkaContextConsumerError(
    RuntimeError
):
    pass


class KafkaContextPersistenceConsumer:

    def __init__(
        self,
        *,
        bootstrap_servers: str,
        topic: str,
        group_id: str,
        decoder,
        auto_offset_reset: str = "earliest",
        consumer=None,
    ) -> None:

        self._topic = topic
        self._decoder = decoder

        if consumer is None:
            self._consumer = Consumer(
                {
                    "bootstrap.servers": (
                        bootstrap_servers
                    ),
                    "group.id": group_id,
                    "enable.auto.commit": False,
                    "enable.auto.offset.store": False,
                    "auto.offset.reset": (
                        auto_offset_reset
                    ),
                }
            )

        else:
            self._consumer = consumer

        self._consumer.subscribe(
            [
                self._topic
            ]
        )

    def wait_until_assigned(
        self,
        *,
        timeout: float = 10.0,
    ) -> None:

        deadline = (
            time.monotonic()
            + timeout
        )

        while (
            time.monotonic()
            < deadline
        ):
            self._consumer.poll(
                0.1
            )

            if (
                self._consumer
                .assignment()
            ):
                return

        raise KafkaContextConsumerError(
            "Kafka context consumer "
            "was not assigned to a "
            "partition before timeout."
        )

    def poll_once(
        self,
        *,
        handler: Callable[
            [ContextTransition],
            Any,
        ],
        timeout: float = 1.0,
    ) -> bool:

        message = (
            self._consumer.poll(
                timeout
            )
        )

        if message is None:
            return False

        error = message.error()

        if error is not None:
            raise KafkaContextConsumerError(
                f"Kafka consumer error: "
                f"{error}"
            )

        payload = message.value()

        if payload is None:
            raise KafkaContextConsumerError(
                "Context topic returned "
                "a tombstone message."
            )

        transition = (
            self._decoder.decode(
                payload
            )
        )

        self._validate_key(
            message_key=(
                message.key()
            ),
            transition=transition,
        )

        # O offset somente poderá ser
        # confirmado após o handler
        # concluir com sucesso.
        handler(
            transition
        )

        self._consumer.commit(
            message=message,
            asynchronous=False,
        )

        return True

    @staticmethod
    def _validate_key(
        *,
        message_key: bytes | None,
        transition: ContextTransition,
    ) -> None:

        expected_key = (
            f"{transition.scope_type.value}:"
            f"{transition.scope_id}:"
            f"{transition.context_logical_name}"
        ).encode(
            "utf-8"
        )

        if (
            message_key
            != expected_key
        ):
            raise KafkaContextConsumerError(
                "Kafka context message key "
                "does not match the "
                "Operational Context "
                "identity."
            )

    def close(
        self,
    ) -> None:
        self._consumer.close()