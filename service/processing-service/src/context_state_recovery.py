from __future__ import annotations
import time
from dataclasses import dataclass
from uuid import uuid4

from confluent_kafka import (
    Consumer,
    KafkaException,
    TopicPartition,
)

from processing_service.apicurio_wire import (
    parse_apicurio_payload,
)

from processing_service.context import (
    ContextTransition,
    ContextTransitionType,
)

from processing_service.context_avro_codec import (
    ContextTransitionAvroCodec,
)

from processing_service.context_kafka import (
    build_context_key,
)


class ContextStateRecoveryError(
    RuntimeError
):
    pass


@dataclass(
    frozen=True,
    slots=True,
)
class RecoveredContextState:
    transition: ContextTransition
    partition: int
    offset: int


class KafkaContextStateRecoverer:
    """
    Reconstrói o último estado confirmado
    de um contexto através do event stream.
    A leitura utiliza um snapshot dos high-watermarks 
    existentes no início da recuperação.
    """

    def __init__(
        self,
        *,
        bootstrap_servers: str,
        topic: str,
        target_key: bytes,
        codec: ContextTransitionAvroCodec,
        content_id: int,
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

        if not target_key:
            raise ValueError(
                "target_key cannot be empty."
            )

        if content_id <= 0:
            raise ValueError(
                "content_id must be positive."
            )

        self._bootstrap_servers = (
            bootstrap_servers
        )

        self._topic = topic
        self._target_key = target_key

        self._codec = codec
        self._content_id = content_id

        self._consumer_factory = (
            consumer_factory
        )

    def recover(
        self,
        *,
        scan_timeout: float = 30.0,
        metadata_timeout: float = 5.0,
    ) -> RecoveredContextState | None:

        if scan_timeout <= 0:
            raise ValueError(
                "scan_timeout must be positive."
            )

        consumer = (
            self._consumer_factory(
                {
                    "bootstrap.servers": (
                        self._bootstrap_servers
                    ),

                    # Grupo efêmero:
                    # recovery utiliza assign()
                    # e não commits de grupo.
                    "group.id": (
                        "ims-context-recovery-"
                        f"{uuid4()}"
                    ),

                    "enable.auto.commit": False,
                    "auto.offset.reset": (
                        "earliest"
                    ),
                }
            )
        )

        try:
            metadata = (
                consumer.list_topics(
                    topic=self._topic,
                    timeout=(
                        metadata_timeout
                    ),
                )
            )

            topic_metadata = (
                metadata.topics.get(
                    self._topic
                )
            )

            if topic_metadata is None:
                raise (
                    ContextStateRecoveryError(
                        "Context topic was "
                        "not found."
                    )
                )

            if topic_metadata.error:
                raise (
                    ContextStateRecoveryError(
                        "Context topic metadata "
                        f"error: "
                        f"{topic_metadata.error}"
                    )
                )

            assignments: list[
                TopicPartition
            ] = []

            target_high: dict[
                int,
                int,
            ] = {}

            reached: dict[
                int,
                bool,
            ] = {}

            for partition_id in sorted(
                topic_metadata.partitions
            ):
                partition = (
                    TopicPartition(
                        self._topic,
                        partition_id,
                    )
                )

                low, high = (
                    consumer
                    .get_watermark_offsets(
                        partition,
                        timeout=(
                            metadata_timeout
                        ),
                    )
                )

                assignments.append(
                    TopicPartition(
                        self._topic,
                        partition_id,
                        low,
                    )
                )

                target_high[
                    partition_id
                ] = high

                reached[
                    partition_id
                ] = (
                    low >= high
                )

            if not assignments:
                raise (
                    ContextStateRecoveryError(
                        "Context topic has "
                        "no partitions."
                    )
                )

            consumer.assign(
                assignments
            )

            deadline = (
                time.monotonic()
                + scan_timeout
            )

            latest: (
                RecoveredContextState
                | None
            ) = None

            matching_partition: (
                int
                | None
            ) = None

            while not all(
                reached.values()
            ):
                if (
                    time.monotonic()
                    >= deadline
                ):
                    raise (
                        ContextStateRecoveryError(
                            "Context state recovery "
                            "did not reach the "
                            "watermark snapshot "
                            "within the configured "
                            "timeout."
                        )
                    )

                message = consumer.poll(
                    0.5
                )

                if message is None:
                    continue

                if message.error():
                    raise KafkaException(
                        message.error()
                    )

                partition_id = (
                    message.partition()
                )

                high = target_high[
                    partition_id
                ]

                # Snapshot boundary.
                if (
                    message.offset()
                    + 1
                    >= high
                ):
                    reached[
                        partition_id
                    ] = True

                # Caso apareçam records
                # posteriores ao snapshot,
                # eles não participam desta
                # recuperação.
                if (
                    message.offset()
                    >= high
                ):
                    continue

                if (
                    message.key()
                    != self._target_key
                ):
                    continue

                value = message.value()

                if value is None:
                    raise (
                        ContextStateRecoveryError(
                            "Context transition "
                            "cannot be a tombstone."
                        )
                    )

                framed = (
                    parse_apicurio_payload(
                        value
                    )
                )

                if (
                    framed.content_id
                    != self._content_id
                ):
                    raise (
                        ContextStateRecoveryError(
                            "Recovered context "
                            "uses an unsupported "
                            "contract contentId."
                        )
                    )

                transition = (
                    self._codec.deserialize(
                        framed.payload
                    )
                )

                if (
                    build_context_key(
                        transition
                    )
                    != self._target_key
                ):
                    raise (
                        ContextStateRecoveryError(
                            "Kafka key and context "
                            "payload identity differ."
                        )
                    )

                if (
                    matching_partition
                    is None
                ):
                    matching_partition = (
                        partition_id
                    )

                elif (
                    matching_partition
                    != partition_id
                ):
                    raise (
                        ContextStateRecoveryError(
                            "The same context key "
                            "was found in multiple "
                            "partitions."
                        )
                    )

                candidate = (
                    RecoveredContextState(
                        transition=transition,
                        partition=partition_id,
                        offset=(
                            message.offset()
                        ),
                    )
                )

                if latest is not None:
                    previous = (
                        latest.transition
                    )

                    # Duplicata física admissível
                    # sob At-Least-Once.
                    if (
                        transition
                        .context_transition_id
                        ==
                        previous
                        .context_transition_id
                    ):
                        if (
                            transition
                            != previous
                        ):
                            raise (
                                ContextStateRecoveryError(
                                    "Duplicate "
                                    "transition identity "
                                    "contains different "
                                    "payload."
                                )
                            )

                        latest = candidate
                        continue

                    if (
                        transition
                        .transition_type
                        ==
                        ContextTransitionType
                        .ESTABLISHED
                    ):
                        raise (
                            ContextStateRecoveryError(
                                "A second ESTABLISHED "
                                "transition was found "
                                "for an already known "
                                "context."
                            )
                        )

                    if (
                        transition.previous_state
                        != previous.current_state
                    ):
                        raise (
                            ContextStateRecoveryError(
                                "Context transition "
                                "continuity is broken."
                            )
                        )

                latest = candidate

            return latest

        finally:
            consumer.close()
