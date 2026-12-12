from __future__ import annotations
import time
from collections.abc import Callable
from typing import Protocol

from confluent_kafka import (
    Consumer,
    KafkaException,
)

from persistence_service.contract import (
    TelemetryObservation,
)


DEFAULT_TELEMETRY_TOPIC = (
    "ims.telemetry.observation"
)

DEFAULT_PERSISTENCE_GROUP = (
    "ims-persistence-telemetry"
)


class TelemetryConsumerError(
    RuntimeError
):
    pass


class TelemetryKafkaKeyError(
    TelemetryConsumerError
):
    pass


class TelemetryDecoder(
    Protocol
):
    def decode(
        self,
        value: bytes,
    ) -> TelemetryObservation:
        ...


class KafkaTelemetryPersistenceConsumer:

    def __init__(
        self,
        *,
        bootstrap_servers: str,
        decoder: TelemetryDecoder,
        topic: str = (
            DEFAULT_TELEMETRY_TOPIC
        ),
        group_id: str = (
            DEFAULT_PERSISTENCE_GROUP
        ),
        auto_offset_reset: str = (
            "earliest"
        ),
        consumer_factory=Consumer,
    ) -> None:

        if not bootstrap_servers:
            raise ValueError(
                "bootstrap_servers "
                "cannot be empty."
            )

        if not topic:
            raise ValueError(
                "topic cannot be empty."
            )

        if not group_id:
            raise ValueError(
                "group_id cannot be empty."
            )

        self._decoder = decoder

        self._consumer = (
            consumer_factory(
                {
                    "bootstrap.servers": (
                        bootstrap_servers
                    ),

                    "group.id": (
                        group_id
                    ),

                    "enable.auto.commit": (
                        False
                    ),

                    "enable.auto.offset.store": (
                        False
                    ),

                    "auto.offset.reset": (
                        auto_offset_reset
                    ),
                }
            )
        )

        self._consumer.subscribe(
            [
                topic
            ]
        )

    def wait_until_assigned(
        self,
        *,
        timeout: float = 10.0,
    ) -> None:
        """
        Aguarda até que o consumer receba
        ao menos uma partição Kafka.
        Necessário em cenários controlados
        onde o teste depende da posição
        inicial do consumer group.
        """

        if timeout <= 0:
            raise ValueError(
                "timeout must be positive."
            )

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

            assignment = (
                self._consumer.assignment()
            )

            if assignment:
                return

        raise TelemetryConsumerError(
            "Kafka consumer did not "
            "receive partition assignment "
            "within the configured timeout."
        )

    def poll_once(
        self,
        *,
        handler: Callable[
            [TelemetryObservation],
            None,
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

        if message.error():
            raise KafkaException(
                message.error()
            )

        value = message.value()

        if value is None:
            raise TelemetryConsumerError(
                "Telemetry message "
                "cannot be a tombstone."
            )

        observation = (
            self._decoder.decode(
                value
            )
        )

        expected_key = str(
            observation.variable_id
        ).encode(
            "utf-8"
        )

        if (
            message.key()
            != expected_key
        ):
            raise TelemetryKafkaKeyError(
                "Kafka key does not "
                "match variable_id."
            )

        # O commit Kafka só pode ocorrer
        # depois da conclusão bem-sucedida
        # do efeito downstream.
        handler(
            observation
        )

        self._consumer.commit(
            message=message,
            asynchronous=False,
        )

        return True

    def close(
        self,
    ) -> None:
        self._consumer.close()