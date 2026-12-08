"""SQLite persistence. One row per document (result kept as JSON) and an append-only
corrections log, which doubles as the deployment's growing gold set."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    id TEXT PRIMARY KEY,           -- sha256 prefix of the PDF
    filename TEXT NOT NULL,
    gr_id TEXT,
    status TEXT NOT NULL,          -- queued | processing | done | failed
    error TEXT,
    engine TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    result TEXT                    -- JSON: {pages: [...], fields: [...]}
);
CREATE TABLE IF NOT EXISTS corrections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id TEXT NOT NULL REFERENCES documents(id),
    field_id TEXT NOT NULL,
    field_name TEXT NOT NULL,
    action TEXT NOT NULL,          -- accept | correct | reject
    old_value TEXT,
    new_value TEXT,
    created_at TEXT NOT NULL
);
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Store:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        with self._conn() as c:
            c.executescript(SCHEMA)

    @contextmanager
    def _conn(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def upsert_document(self, doc_id: str, filename: str, gr_id: str | None) -> None:
        with self._conn() as c:
            c.execute(
                "INSERT INTO documents (id, filename, gr_id, status, created_at, updated_at) "
                "VALUES (?, ?, ?, 'queued', ?, ?) "
                "ON CONFLICT(id) DO UPDATE SET status='queued', error=NULL, updated_at=excluded.updated_at",
                (doc_id, filename, gr_id, now(), now()),
            )

    def set_status(self, doc_id: str, status: str, error: str | None = None) -> None:
        with self._conn() as c:
            c.execute(
                "UPDATE documents SET status=?, error=?, updated_at=? WHERE id=?",
                (status, error, now(), doc_id),
            )

    def save_result(self, doc_id: str, engine: str, result: dict[str, Any]) -> None:
        with self._conn() as c:
            c.execute(
                "UPDATE documents SET status='done', engine=?, result=?, updated_at=? WHERE id=?",
                (engine, json.dumps(result, ensure_ascii=False), now(), doc_id),
            )

    def get(self, doc_id: str) -> dict[str, Any] | None:
        with self._conn() as c:
            row = c.execute("SELECT * FROM documents WHERE id=?", (doc_id,)).fetchone()
        if row is None:
            return None
        doc = dict(row)
        doc["result"] = json.loads(doc["result"]) if doc["result"] else None
        return doc

    def list(self) -> list[dict[str, Any]]:
        with self._conn() as c:
            rows = c.execute(
                "SELECT id, filename, gr_id, status, error, engine, created_at, updated_at, result "
                "FROM documents ORDER BY created_at DESC"
            ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            res = json.loads(d.pop("result")) if r["result"] else None
            fields = res["fields"] if res else []
            d["summary"] = summarize(fields)
            out.append(d)
        return out

    def record_correction(
        self, doc_id: str, field_id: str, field_name: str, action: str,
        old: str | None, new: str | None,
    ) -> None:
        with self._conn() as c:
            c.execute(
                "INSERT INTO corrections (document_id, field_id, field_name, action, old_value, "
                "new_value, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (doc_id, field_id, field_name, action, old, new, now()),
            )

    def corrections(self) -> list[dict[str, Any]]:
        with self._conn() as c:
            return [dict(r) for r in c.execute("SELECT * FROM corrections ORDER BY id").fetchall()]


def summarize(fields: list[dict[str, Any]]) -> dict[str, Any]:
    by_status: dict[str, int] = {}
    for f in fields:
        by_status[f["status"]] = by_status.get(f["status"], 0) + 1
    get = lambda n: next((f["value"] for f in fields if f["name"] == n), None)  # noqa: E731
    return {
        "fields": len(fields),
        "by_status": by_status,
        "subject": get("subject"),
        "department": get("department"),
        "date": get("date"),
        "gr_number": get("gr_number"),
        "amounts": sum(1 for f in fields if f["name"] == "amount"),
        "amount_max": max((float(f["value"]) for f in fields if f["name"] == "amount"), default=None),
    }
