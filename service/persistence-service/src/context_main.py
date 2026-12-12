from __future__ import annotations
import logging
import os

from persistence_service.context_decoder import (
    ContextMessageDecoder,
)

from persistence_service.context_kafka_consumer import (
    KafkaContextPersistenceConsumer,
)

from persistence_service.context_repository import (
    ContextPersistenceOutcome,
    PostgresContextRepository,
)

from persistence_service.registry_client import (
    ApicurioRegistryClient,
)


LOGGER = logging.getLogger(
    "persistence_service.context"
)


DEFAULT_KAFKA_BOOTSTRAP_SERVERS = (
    "localhost:9092"
)

DEFAULT_CONTEXT_TOPIC = (
    "ims.context.transition"
)

DEFAULT_CONTEXT_GROUP_ID = (
    "ims-persistence-context"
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

    context_topic = (
        os.getenv(
            "KAFKA_CONTEXT_TOPIC",
            DEFAULT_CONTEXT_TOPIC,
        )
    )

    group_id = (
        os.getenv(
            "KAFKA_CONTEXT_GROUP_ID",
            DEFAULT_CONTEXT_GROUP_ID,
        )
    )

    registry_url = (
        os.getenv(
            "APICURIO_REGISTRY_URL",
            DEFAULT_APICURIO_REGISTRY_URL,
        )
    )

    LOGGER.info(
        "Starting IMS Context "
        "Persistence Service."
    )

    LOGGER.info(
        "Kafka bootstrap=%s "
        "topic=%s "
        "group=%s",
        bootstrap_servers,
        context_topic,
        group_id,
    )

    registry = (
        ApicurioRegistryClient(
            registry_url
        )
    )

    decoder = (
        ContextMessageDecoder(
            registry_client=registry
        )
    )

    repository = (
        PostgresContextRepository
        .connect(
            database_url
        )
    )

    consumer = (
        KafkaContextPersistenceConsumer(
            bootstrap_servers=(
                bootstrap_servers
            ),
            topic=context_topic,
            group_id=group_id,
            decoder=decoder,
            auto_offset_reset=(
                "earliest"
            ),
        )
    )

    processed_count = 0
    inserted_count = 0
    duplicate_count = 0

    def persist_transition(
        transition,
    ) -> None:

        nonlocal processed_count
        nonlocal inserted_count
        nonlocal duplicate_count

        result = (
            repository.persist(
                transition
            )
        )

        processed_count += 1

        if (
            result.outcome
            == ContextPersistenceOutcome.INSERTED
        ):
            inserted_count += 1

            LOGGER.info(
                "Context persisted "
                "context=%s "
                "state=%s "
                "scope=%s:%s "
                "effective_at=%s",
                transition.context_logical_name,
                transition.current_state,
                transition.scope_type.value,
                transition.scope_logical_name,
                transition.effective_at,
            )

        elif (
            result.outcome
            == ContextPersistenceOutcome.DUPLICATE
        ):
            duplicate_count += 1

            LOGGER.info(
                "Duplicate context ignored "
                "transition_id=%s",
                transition.context_transition_id,
            )

        if (
            processed_count % 100
            == 0
        ):
            LOGGER.info(
                "Context persistence "
                "processed=%d "
                "inserted=%d "
                "duplicates=%d",
                processed_count,
                inserted_count,
                duplicate_count,
            )

    try:
        LOGGER.info(
            "Context persistence "
            "consumer started."
        )

        while True:
            consumer.poll_once(
                handler=(
                    persist_transition
                ),
                timeout=1.0,
            )

    finally:
        LOGGER.info(
            "Stopping IMS Context "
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
            "Context Persistence Service "
            "interrupted."
        )

        return 0

    except Exception:
        LOGGER.exception(
            "Context Persistence Service "
            "terminated unexpectedly."
        )

        return 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )