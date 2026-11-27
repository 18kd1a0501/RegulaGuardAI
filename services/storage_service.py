import json
from app.database import get_connection


def init_storage():

    with get_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS app_storage (
                storage_key TEXT PRIMARY KEY,
                storage_value TEXT NOT NULL
            )
        """)


def save_data(key, data):

    with get_connection() as conn:

        conn.execute("""
            INSERT INTO app_storage (
                storage_key,
                storage_value
            )
            VALUES (?, ?)
            ON CONFLICT(storage_key)
            DO UPDATE SET
                storage_value = excluded.storage_value
        """, (
            key,
            json.dumps(data)
        ))


def load_data(key, default=None):

    with get_connection() as conn:

        row = conn.execute("""
            SELECT storage_value
            FROM app_storage
            WHERE storage_key = ?
        """, (key,)).fetchone()

    if row is None:
        return default

    return json.loads(row["storage_value"])