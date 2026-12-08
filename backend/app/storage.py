import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from app.schemas import Analysis, AnalysisListItem, AnalysisResult

SCHEMA = """
CREATE TABLE IF NOT EXISTS analyses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL,
    data TEXT NOT NULL
)
"""

TITLE_LENGTH = 70


def make_title(description: str) -> str:
    first_line = next((line.strip() for line in description.splitlines() if line.strip()), "Analiz")
    return first_line if len(first_line) <= TITLE_LENGTH else first_line[: TITLE_LENGTH - 1].rstrip() + "…"


class AnalysisStore:
    def __init__(self, path: str):
        self.path = path
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute(SCHEMA)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.path)
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    def save(self, result: AnalysisResult) -> Analysis:
        title = make_title(result.description)
        created_at = datetime.now(timezone.utc)
        with self._connect() as connection:
            cursor = connection.execute(
                "INSERT INTO analyses (title, status, created_at, data) VALUES (?, ?, ?, ?)",
                (title, result.status.value, created_at.isoformat(), result.model_dump_json()),
            )
            analysis_id = cursor.lastrowid
        return Analysis(**result.model_dump(), id=analysis_id, title=title, created_at=created_at)

    def get(self, analysis_id: int) -> Analysis | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT id, title, created_at, data FROM analyses WHERE id = ?", (analysis_id,)
            ).fetchone()
        if row is None:
            return None
        return Analysis(**json.loads(row[3]), id=row[0], title=row[1], created_at=row[2])

    def list(self) -> list[AnalysisListItem]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT id, title, status, created_at FROM analyses ORDER BY id DESC"
            ).fetchall()
        return [AnalysisListItem(id=r[0], title=r[1], status=r[2], created_at=r[3]) for r in rows]

    def delete(self, analysis_id: int) -> bool:
        with self._connect() as connection:
            cursor = connection.execute("DELETE FROM analyses WHERE id = ?", (analysis_id,))
            deleted = cursor.rowcount > 0
        return deleted
