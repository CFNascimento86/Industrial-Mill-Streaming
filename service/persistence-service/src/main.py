from __future__ import annotations
import logging
import os

from persistence_service.kafka_consumer import (
    KafkaTelemetryPersistenceConsumer,
)

from persistence_service.registry_client import (
    ApicurioRegistryClient,
)

from persistence_service.telemetry_decoder import (
    TelemetryMessageDecoder,
)

from persistence_service.telemetry_repository import (
    PersistenceOutcome,
    PostgresTelemetryRepository,
)


LOGGER = logging.getLogger(
    "persistence_service"
)


DEFAULT_KAFKA_BOOTSTRAP_SERVERS = (
    "localhost:9092"
)

DEFAULT_TELEMETRY_TOPIC = (
    "ims.telemetry.observation"
)

DEFAULT_GROUP_ID = (
    "ims-persistence-telemetry"
)

DEFAULT_APICURIO_REGISTRY_URL = (
    "http://localhost:8080"
    "/apis/registry/v3"
)


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,

        format=(
            "%(asctime)s "
            "%(levelname)s "
            "%(name)s "
            "%(message)s"
        ),
    )


def require_environment(
    name: str,
) -> str:

    value = os.getenv(
        name
    )

    if not value:
        raise RuntimeError(
            f"Required environment "
            f"variable '{name}' "
            "is not configured."
        )

    return value


def run() -> None:

    database_url = (
        require_environment(
            "DATABASE_URL"
        )
    )

    bootstrap_servers = (
        os.getenv(
            "KAFKA_BOOTSTRAP_SERVERS",
            DEFAULT_KAFKA_BOOTSTRAP_SERVERS,
        )
    )

    telemetry_topic = (
        os.getenv(
            "KAFKA_TELEMETRY_TOPIC",
            DEFAULT_TELEMETRY_TOPIC,
        )
    )

    group_id = (
        os.getenv(
            "KAFKA_PERSISTENCE_GROUP_ID",
            DEFAULT_GROUP_ID,
        )
    )

    registry_url = (
        os.getenv(
            "APICURIO_REGISTRY_URL",
            DEFAULT_APICURIO_REGISTRY_URL,
        )
    )

    LOGGER.info(
        "Starting IMS Persistence Service."
    )

    LOGGER.info(
        "Kafka bootstrap=%s "
        "topic=%s "
        "group=%s",
        bootstrap_servers,
        telemetry_topic,
        group_id,
    )

    registry = (
        ApicurioRegistryClient(
            registry_url
        )
    )

    decoder = (
        TelemetryMessageDecoder(
            registry_client=registry
        )
    )

    repository = (
        PostgresTelemetryRepository
        .connect(
            database_url
        )
    )

    consumer = (
        KafkaTelemetryPersistenceConsumer(
            bootstrap_servers=(
                bootstrap_servers
            ),

            topic=telemetry_topic,

            group_id=group_id,

            auto_offset_reset=(
                "earliest"
            ),

            decoder=decoder,
        )
    )

    processed_count = 0
    inserted_count = 0
    duplicate_count = 0

    def persist_observation(
        observation,
    ) -> None:

        nonlocal processed_count
        nonlocal inserted_count
        nonlocal duplicate_count

        result = (
            repository.persist(
                observation
            )
        )

        processed_count += 1

        if (
            result.outcome
            == PersistenceOutcome.INSERTED
        ):
            inserted_count += 1

        elif (
            result.outcome
            == PersistenceOutcome.DUPLICATE
        ):
            duplicate_count += 1

        if (
            processed_count % 100
            == 0
        ):
            LOGGER.info(
                "Telemetry persistence "
                "processed=%d "
                "inserted=%d "
                "duplicates=%d",
                processed_count,
                inserted_count,
                duplicate_count,
            )

    try:
        LOGGER.info(
            "Persistence consumer started."
        )

        while True:
            consumer.poll_once(
                handler=(
                    persist_observation
                ),
                timeout=1.0,
            )

    finally:
        LOGGER.info(
            "Stopping IMS "
            "Persistence Service."
        )

        consumer.close()
        repository.close()


def main() -> int:

    configure_logging()

    try:
        run()

        return 0

    except KeyboardInterrupt:
        LOGGER.info(
            "Persistence Service "
            "interrupted."
        )

        return 0

    except Exception:
        LOGGER.exception(
            "Persistence Service "
            "terminated unexpectedly."
        )

        return 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )