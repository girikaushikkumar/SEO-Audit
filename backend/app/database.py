import json
import sqlite3
from pathlib import Path
from typing import Any

DB_PATH = Path(__file__).resolve().parents[1] / "data" / "audits.db"


def get_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db() -> None:
    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS audits (
                audit_id TEXT PRIMARY KEY,
                url TEXT NOT NULL,
                status TEXT NOT NULL,
                result_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )


def save_audit(result: dict[str, Any]) -> None:
    with get_connection() as connection:
        connection.execute(
            """
            INSERT OR REPLACE INTO audits
                (audit_id, url, status, result_json, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                result["audit_id"],
                result["url"],
                result["status"],
                json.dumps(result),
                result["created_at"],
            ),
        )


def fetch_audit(audit_id: str) -> dict[str, Any] | None:
    with get_connection() as connection:
        row = connection.execute(
            "SELECT result_json FROM audits WHERE audit_id = ?",
            (audit_id,),
        ).fetchone()

    if row is None:
        return None

    return json.loads(row["result_json"])
