from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from .config import DATA_DIR, DB_PATH, UPLOAD_DIR


def init_db() -> None:
    DATA_DIR.mkdir(exist_ok=True)
    UPLOAD_DIR.mkdir(exist_ok=True)
    with connect() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                content_type TEXT,
                source_path TEXT NOT NULL,
                char_count INTEGER NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS chunks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                document_id INTEGER NOT NULL,
                chunk_index INTEGER NOT NULL,
                text TEXT NOT NULL,
                embedding TEXT NOT NULL,
                FOREIGN KEY(document_id) REFERENCES documents(id)
            );

            CREATE INDEX IF NOT EXISTS idx_chunks_document_id
            ON chunks(document_id);
            """
        )


@contextmanager
def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def create_document(filename: str, content_type: str | None, source_path: Path, text: str) -> int:
    with connect() as conn:
        cur = conn.execute(
            """
            INSERT INTO documents (filename, content_type, source_path, char_count, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                filename,
                content_type,
                str(source_path),
                len(text),
                datetime.now(timezone.utc).isoformat(),
            ),
        )
        return int(cur.lastrowid)


def insert_chunks(document_id: int, chunk_rows: Iterable[tuple[int, str, list[float]]]) -> None:
    with connect() as conn:
        conn.executemany(
            """
            INSERT INTO chunks (document_id, chunk_index, text, embedding)
            VALUES (?, ?, ?, ?)
            """,
            [
                (document_id, index, text, json.dumps(vector))
                for index, text, vector in chunk_rows
            ],
        )


def list_documents() -> list[dict]:
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT d.id, d.filename, d.content_type, d.char_count, d.created_at, COUNT(c.id) AS chunks
            FROM documents d
            LEFT JOIN chunks c ON c.document_id = d.id
            GROUP BY d.id
            ORDER BY d.created_at DESC
            """
        ).fetchall()
    return [dict(row) for row in rows]


def fetch_chunks() -> list[dict]:
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT c.id, c.document_id, c.chunk_index, c.text, c.embedding, d.filename
            FROM chunks c
            JOIN documents d ON d.id = c.document_id
            """
        ).fetchall()
    chunks = []
    for row in rows:
        item = dict(row)
        item["embedding"] = json.loads(item["embedding"])
        chunks.append(item)
    return chunks
