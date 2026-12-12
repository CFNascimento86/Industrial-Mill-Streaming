from __future__ import annotations
import argparse
import logging
import os
import time
from pathlib import Path

from analytics_service.materializer import (
    SqlKpiMaterializer,
)


LOGGER = logging.getLogger(
    "analytics_service"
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


def positive_seconds(
    value: str,
) -> float:

    try:
        parsed = float(
            value
        )

    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            "interval must be numeric."
        ) from exc

    if parsed <= 0:
        raise argparse.ArgumentTypeError(
            "interval must be greater "
            "than zero."
        )

    return parsed


def parse_args() -> argparse.Namespace:

    parser = argparse.ArgumentParser(
        description=(
            "IMS Analytics KPI "
            "materialization job."
        )
    )

    parser.add_argument(
        "--interval-seconds",
        type=positive_seconds,
        default=None,
        help=(
            "Run continuously, waiting "
            "the configured number of "
            "seconds between executions. "
            "If omitted, the job runs once."
        ),
    )

    return parser.parse_args()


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


def resolve_repository_root() -> Path:

    return (
        Path(__file__)
        .resolve()
        .parents[4]
    )


def resolve_sql_path() -> Path:

    configured_path = os.getenv(
        "KPI_MATERIALIZATION_SQL"
    )

    if configured_path:
        return Path(
            configured_path
        ).resolve()

    repository_root = (
        resolve_repository_root()
    )

    return (
        repository_root
        / "database"
        / "analytics"
        / (
            "materialize_"
            "average_bagasse_moisture.sql"
        )
    )


def materialize_once(
    materializer: SqlKpiMaterializer,
) -> None:

    LOGGER.info(
        "Starting KPI materialization."
    )

    started_at = (
        time.monotonic()
    )

    result = (
        materializer.materialize()
    )

    elapsed = (
        time.monotonic()
        - started_at
    )

    LOGGER.info(
        "KPI materialization completed "
        "affected_rows=%d "
        "duration_seconds=%.3f",
        result.affected_rows,
        elapsed,
    )


def run(
    *,
    interval_seconds: float | None,
) -> None:

    database_url = (
        require_environment(
            "DATABASE_URL"
        )
    )

    sql_path = (
        resolve_sql_path()
    )

    LOGGER.info(
        "IMS Analytics Job initialized."
    )

    LOGGER.info(
        "Materialization SQL=%s",
        sql_path,
    )

    materializer = (
        SqlKpiMaterializer(
            database_url=(
                database_url
            ),
            sql_path=(
                sql_path
            ),
        )
    )

    if interval_seconds is None:

        LOGGER.info(
            "Execution mode=ONE_SHOT"
        )

        materialize_once(
            materializer
        )

        return

    LOGGER.info(
        "Execution mode=PERIODIC "
        "interval_seconds=%.1f",
        interval_seconds,
    )

    while True:

        materialize_once(
            materializer
        )

        LOGGER.info(
            "Next materialization "
            "in %.1f seconds.",
            interval_seconds,
        )

        time.sleep(
            interval_seconds
        )


def main() -> int:

    configure_logging()

    args = parse_args()

    try:
        run(
            interval_seconds=(
                args.interval_seconds
            )
        )

        return 0

    except KeyboardInterrupt:

        LOGGER.info(
            "IMS Analytics Job "
            "stopped by user."
        )

        return 0

    except Exception:

        LOGGER.exception(
            "IMS Analytics Job failed."
        )

        return 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )