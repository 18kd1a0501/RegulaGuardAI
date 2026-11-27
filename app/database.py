import sqlite3
import json

from pathlib import Path
from datetime import datetime, timezone
from contextlib import contextmanager

DB_PATH = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "regulaguard.db"
)


@contextmanager
def get_connection():

    DB_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    try:

        yield conn
        conn.commit()

    except Exception:

        conn.rollback()
        raise

    finally:

        conn.close()


def init_db():

    with get_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS findings (
                finding_id TEXT PRIMARY KEY,
                finding_data TEXT NOT NULL,
                review_status TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                finding_id TEXT,
                actor TEXT,
                action TEXT,
                remarks TEXT,
                old_data TEXT,
                new_data TEXT,
                timestamp TEXT
            )
        """)


def save_findings(findings):

    with get_connection() as conn:

        conn.execute("BEGIN IMMEDIATE")

        rows = conn.execute("""
            SELECT finding_data
            FROM findings
        """).fetchall()

        existing_ids = set()

        for row in rows:

            item = json.loads(
                row["finding_data"]
            )

            obligation_id = item.get(
                "obligation_id"
            )

            if obligation_id:

                existing_ids.add(obligation_id)

        for finding in findings:

            obligation_id = finding.get(
                "obligation_id"
            )

            if obligation_id in existing_ids:

                continue

            conn.execute("""
                INSERT OR IGNORE INTO findings
                VALUES (?, ?, ?)
            """, (
                finding["finding_id"],
                json.dumps(finding),
                finding.get(
                    "review_status", "Pending"
                )
            ))

            if obligation_id:

                existing_ids.add(obligation_id)


def load_findings():

    with get_connection() as conn:

        rows = conn.execute("""
            SELECT * FROM findings
            ORDER BY finding_id
        """).fetchall()

    results = []

    for row in rows:

        item = json.loads(row["finding_data"])

        item["review_status"] = (
            row["review_status"]
        )

        results.append(item)

    return results


def review_finding(
    finding_id,
    actor,
    decision,
    remarks,
    updated_data
):

    if decision not in [
        "Approved", "Edited", "Rejected"
    ]:
        raise ValueError("Invalid decision")

    with get_connection() as conn:

        row = conn.execute("""
            SELECT finding_data, review_status
            FROM findings
            WHERE finding_id = ?
        """, (finding_id,)).fetchone()

        if row is None:
            raise ValueError("Finding not found")

        old_data = json.loads(
            row["finding_data"]
        )

        old_data["review_status"] = (
            row["review_status"]
        )

        new_data = dict(updated_data)

        new_data["review_status"] = decision

        conn.execute("""
            UPDATE findings
            SET finding_data = ?,
                review_status = ?
            WHERE finding_id = ?
        """, (
            json.dumps(new_data),
            decision,
            finding_id
        ))

        conn.execute("""
            INSERT INTO audit_logs (
                finding_id,
                actor,
                action,
                remarks,
                old_data,
                new_data,
                timestamp
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            finding_id,
            actor,
            decision,
            remarks,
            json.dumps(old_data),
            json.dumps(new_data),
            datetime.now(timezone.utc).isoformat()
        ))


def load_audit_logs():

    with get_connection() as conn:

        rows = conn.execute("""
            SELECT *
            FROM audit_logs
            ORDER BY id DESC
        """).fetchall()

    return [dict(row) for row in rows]