from __future__ import annotations

import sqlite3
from pathlib import Path


DB_PATH = Path("parkgolf.db")


def resolve_db_path(db_path: str | Path | None = None) -> Path:
    return Path(db_path or DB_PATH)


def database_exists(db_path: str | Path | None = None) -> bool:
    return resolve_db_path(db_path).exists()


def get_connection(db_path: str | Path | None = None) -> sqlite3.Connection:
    connection = sqlite3.connect(resolve_db_path(db_path))
    connection.row_factory = sqlite3.Row
    return connection


def fetch_course(db_path: str | Path, course_id: int) -> sqlite3.Row | None:
    with get_connection(db_path) as conn:
        return conn.execute(
            """
            SELECT
                id,
                name,
                region,
                city,
                address,
                phone,
                hours,
                homepage,
                holes,
                map_url,
                source_url
            FROM courses
            WHERE id = ?
            """,
            (course_id,),
        ).fetchone()


def fetch_correction_requests(db_path: str | Path) -> list[sqlite3.Row]:
    with get_connection(db_path) as conn:
        return conn.execute(
            """
            SELECT
                correction_requests.id,
                correction_requests.request_type,
                correction_requests.field_name,
                correction_requests.status,
                correction_requests.requester_contact,
                correction_requests.created_at,
                courses.name AS course_name
            FROM correction_requests
            JOIN courses ON courses.id = correction_requests.course_id
            ORDER BY correction_requests.created_at DESC, correction_requests.id DESC
            """
        ).fetchall()


def fetch_correction_request(db_path: str | Path, request_id: int) -> sqlite3.Row | None:
    with get_connection(db_path) as conn:
        return conn.execute(
            """
            SELECT
                correction_requests.id,
                correction_requests.request_type,
                correction_requests.field_name,
                correction_requests.current_value,
                correction_requests.requested_value,
                correction_requests.reason,
                correction_requests.requester_name,
                correction_requests.requester_contact,
                correction_requests.relationship_to_course,
                correction_requests.evidence_url,
                correction_requests.evidence_note,
                correction_requests.status,
                correction_requests.reviewer_note,
                correction_requests.created_at,
                courses.id AS course_id,
                courses.name AS course_name,
                courses.region AS course_region,
                courses.city AS course_city,
                courses.address AS course_address
            FROM correction_requests
            JOIN courses ON courses.id = correction_requests.course_id
            WHERE correction_requests.id = ?
            """,
            (request_id,),
        ).fetchone()
