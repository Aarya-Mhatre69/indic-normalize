"""SQLite persistence. One row per document (result kept as JSON) and an append-only
corrections log, which doubles as the deployment's growing gold set."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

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
    result TEXT,                   -- JSON: {pages: [...], fields: [...]}
    summary TEXT                   -- JSON: small digest so listing never parses results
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
            self._migrate(c)

    @staticmethod
    def _migrate(c: sqlite3.Connection) -> None:
        """Add and backfill the summary column on databases created before it existed."""
        if "summary" not in {r["name"] for r in c.execute("PRAGMA table_info(documents)")}:
            c.execute("ALTER TABLE documents ADD COLUMN summary TEXT")
        for r in c.execute(
            "SELECT id, result FROM documents WHERE summary IS NULL AND result IS NOT NULL"
        ).fetchall():
            digest = summarize(json.loads(r["result"])["fields"])
            c.execute("UPDATE documents SET summary=? WHERE id=?",
                      (json.dumps(digest, ensure_ascii=False), r["id"]))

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
                "ON CONFLICT(id) DO UPDATE SET status='queued', error=NULL, "
                "updated_at=excluded.updated_at",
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
                "UPDATE documents SET status='done', engine=?, result=?, summary=?, updated_at=? "
                "WHERE id=?",
                (engine, json.dumps(result, ensure_ascii=False),
                 json.dumps(summarize(result["fields"]), ensure_ascii=False), now(), doc_id),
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
                "SELECT id, filename, gr_id, status, error, engine, created_at, "
                "updated_at, summary "
                "FROM documents ORDER BY created_at DESC"
            ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["summary"] = json.loads(d["summary"]) if d["summary"] else summarize([])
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

    def corrections(self, doc_id: str | None = None) -> list[dict[str, Any]]:
        sql = "SELECT * FROM corrections"
        args: tuple[str, ...] = ()
        if doc_id is not None:
            sql, args = f"{sql} WHERE document_id=?", (doc_id,)
        with self._conn() as c:
            return [dict(r) for r in c.execute(f"{sql} ORDER BY id", args).fetchall()]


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
        "amount_max": max(
            (float(f["value"]) for f in fields if f["name"] == "amount"), default=None
        ),
    }
