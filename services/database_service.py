import sqlite3
import json

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATABASE_PATH = PROJECT_ROOT / "geopulse.db"


def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():

    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS reports (
                report_id TEXT PRIMARY KEY,
                generated_at TEXT NOT NULL,
                report_json TEXT NOT NULL
            )
        """)

        connection.commit()


def save_report(report: dict):

    initialize_database()

    with get_connection() as connection:

        connection.execute(
            """
            INSERT OR REPLACE INTO reports
            (report_id, generated_at, report_json)
            VALUES (?, ?, ?)
            """,
            (
                report["report_id"],
                report["generated_at"],
                json.dumps(report)
            )
        )

        connection.commit()

    return {
        "saved": True,
        "report_id": report["report_id"]
    }


def get_report(report_id: str):

    initialize_database()

    with get_connection() as connection:

        result = connection.execute(
            """
            SELECT report_json
            FROM reports
            WHERE report_id = ?
            """,
            (report_id,)
        ).fetchone()

    if result is None:
        return None

    return json.loads(result["report_json"])


def get_all_reports(limit: int = 20, offset: int = 0):

    initialize_database()

    with get_connection() as connection:

        results = connection.execute(
            """
            SELECT report_id, generated_at, report_json
            FROM reports
            ORDER BY generated_at DESC
            LIMIT ? OFFSET ?
            """,
            (limit, offset)
        ).fetchall()

    reports = []

    for row in results:

        report = json.loads(row["report_json"])

        reports.append({
            "report_id": row["report_id"],
            "generated_at": row["generated_at"],
            "report_title": report.get("report_title"),
            "image_details": report.get("image_details"),
            "detection_status": report.get(
                "detection_findings", {}
            ).get("status", "unknown")
        })

    return reports