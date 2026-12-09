
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

DB_PATH = Path(__file__).resolve().parent.parent / "metadata.db"


def get_connection():
    return sqlite3.connect(DB_PATH)


def initialize_database():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS uploaded_files (
                file_id TEXT PRIMARY KEY,
                original_filename TEXT NOT NULL,
                stored_filename TEXT NOT NULL,
                file_type TEXT NOT NULL,
                size_bytes INTEGER NOT NULL,
                uploaded_at TEXT NOT NULL,
                status TEXT NOT NULL
            )
        """)


def save_file_metadata(
    file_id,
    original_filename,
    stored_filename,
    file_type,
    size_bytes,
):
    uploaded_at = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:
        connection.execute("""
            INSERT INTO uploaded_files (
                file_id,
                original_filename,
                stored_filename,
                file_type,
                size_bytes,
                uploaded_at,
                status
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            file_id,
            original_filename,
            stored_filename,
            file_type,
            size_bytes,
            uploaded_at,
            "uploaded",
        ))


def get_file_metadata(file_id):
    with get_connection() as connection:
        connection.row_factory = sqlite3.Row

        result = connection.execute(
            "SELECT * FROM uploaded_files WHERE file_id = ?",
            (file_id,),
        ).fetchone()

        return dict(result) if result else None


initialize_database()
