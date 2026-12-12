from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import psycopg


class AnalyticsMaterializationError(
    RuntimeError
):
    pass


@dataclass(
    frozen=True,
    slots=True,
)
class MaterializationResult:
    affected_rows: int


class SqlKpiMaterializer:

    def __init__(
        self,
        *,
        database_url: str,
        sql_path: Path,
    ) -> None:

        if not database_url.strip():
            raise ValueError(
                "database_url cannot be empty."
            )

        self._database_url = (
            database_url
        )

        self._sql_path = (
            sql_path
        )

    def materialize(
        self,
    ) -> MaterializationResult:

        sql = self._load_sql()

        try:
            with psycopg.connect(
                self._database_url
            ) as connection:

                with connection.cursor() as cursor:

                    cursor.execute(
                        sql
                    )

                    affected_rows = (
                        cursor.rowcount
                    )

            return MaterializationResult(
                affected_rows=(
                    max(
                        affected_rows,
                        0,
                    )
                )
            )

        except psycopg.Error as exc:
            raise AnalyticsMaterializationError(
                "KPI materialization failed."
            ) from exc

    def _load_sql(
        self,
    ) -> str:

        if not self._sql_path.exists():
            raise AnalyticsMaterializationError(
                "Materialization SQL "
                f"not found: "
                f"{self._sql_path}"
            )

        sql = self._sql_path.read_text(
            encoding="utf-8"
        )

        if not sql.strip():
            raise AnalyticsMaterializationError(
                "Materialization SQL "
                "cannot be empty."
            )

        return sql