from __future__ import annotations

import sqlite3
from pathlib import Path


DB_PATH = Path("parkgolf.db")

ALLOWED_COURSE_SORTS = {
    "name_asc": "name COLLATE NOCASE ASC, id ASC",
    "region_asc": "region COLLATE NOCASE ASC, city COLLATE NOCASE ASC, name COLLATE NOCASE ASC",
    "holes_desc": "CASE WHEN holes IS NULL THEN 1 ELSE 0 END, holes DESC, name COLLATE NOCASE ASC",
}
ALLOWED_CORRECTION_STATUSES = ("접수", "검토중", "추가확인필요", "승인", "반려")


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


def fetch_courses(
    db_path: str | Path,
    region: str = "",
    query: str = "",
    sort: str = "name_asc",
) -> list[sqlite3.Row]:
    conditions: list[str] = []
    params: list[str] = []

    if region:
        conditions.append("region = ?")
        params.append(region)

    if query:
        conditions.append("name LIKE ?")
        params.append(f"%{query}%")

    where_sql = ""
    if conditions:
        where_sql = "WHERE " + " AND ".join(conditions)

    order_sql = ALLOWED_COURSE_SORTS.get(sort, ALLOWED_COURSE_SORTS["name_asc"])

    with get_connection(db_path) as conn:
        return conn.execute(
            f"""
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
            {where_sql}
            ORDER BY {order_sql}
            """,
            params,
        ).fetchall()


def fetch_regions(db_path: str | Path) -> list[str]:
    with get_connection(db_path) as conn:
        return [
            row["region"]
            for row in conn.execute(
                """
                SELECT DISTINCT region
                FROM courses
                WHERE region IS NOT NULL AND region != ''
                ORDER BY region COLLATE NOCASE ASC
                """
            ).fetchall()
        ]


def fetch_featured_courses(
    db_path: str | Path,
    limit: int = 4,
) -> list[sqlite3.Row]:
    with get_connection(db_path) as conn:
        return conn.execute(
            """
            SELECT
                id,
                name,
                region,
                city,
                address,
                holes
            FROM courses
            ORDER BY
                CASE WHEN holes IS NULL THEN 1 ELSE 0 END,
                holes DESC,
                name COLLATE NOCASE ASC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()


def fetch_correction_filter_options(db_path: str | Path) -> dict[str, list[str]]:
    with get_connection(db_path) as conn:
        request_types = [
            row["request_type"]
            for row in conn.execute(
                """
                SELECT DISTINCT request_type
                FROM correction_requests
                WHERE request_type IS NOT NULL AND request_type != ''
                ORDER BY request_type COLLATE NOCASE ASC
                """
            ).fetchall()
        ]
        field_names = [
            row["field_name"]
            for row in conn.execute(
                """
                SELECT DISTINCT field_name
                FROM correction_requests
                WHERE field_name IS NOT NULL AND field_name != ''
                ORDER BY field_name COLLATE NOCASE ASC
                """
            ).fetchall()
        ]

    return {
        "statuses": list(ALLOWED_CORRECTION_STATUSES),
        "request_types": request_types,
        "field_names": field_names,
    }


def fetch_correction_requests(
    db_path: str | Path,
    status: str = "",
    request_type: str = "",
    field_name: str = "",
) -> list[sqlite3.Row]:
    conditions: list[str] = []
    params: list[str] = []

    if status:
        conditions.append("correction_requests.status = ?")
        params.append(status)

    if request_type:
        conditions.append("correction_requests.request_type = ?")
        params.append(request_type)

    if field_name:
        conditions.append("correction_requests.field_name = ?")
        params.append(field_name)

    where_sql = ""
    if conditions:
        where_sql = "WHERE " + " AND ".join(conditions)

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
            """
            + where_sql
            + """
            ORDER BY correction_requests.created_at DESC, correction_requests.id DESC
            """,
            params,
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


def fetch_correction_request_logs(
    db_path: str | Path,
    request_id: int,
) -> list[sqlite3.Row]:
    with get_connection(db_path) as conn:
        return conn.execute(
            """
            SELECT
                old_status,
                new_status,
                reviewer_note,
                changed_at
            FROM correction_request_logs
            WHERE correction_request_id = ?
            ORDER BY changed_at DESC, id DESC
            """,
            (request_id,),
        ).fetchall()


def update_correction_request_status(
    db_path: str | Path,
    request_id: int,
    new_status: str,
    reviewer_note: str,
) -> sqlite3.Row | None:
    with get_connection(db_path) as conn:
        current_row = conn.execute(
            "SELECT status FROM correction_requests WHERE id = ?",
            (request_id,),
        ).fetchone()

        if current_row is None:
            return None

        conn.execute(
            """
            UPDATE correction_requests
            SET status = ?, reviewer_note = ?
            WHERE id = ?
            """,
            (new_status, reviewer_note, request_id),
        )
        conn.execute(
            """
            INSERT INTO correction_request_logs (
                correction_request_id,
                old_status,
                new_status,
                reviewer_note
            ) VALUES (?, ?, ?, ?)
            """,
            (request_id, current_row["status"], new_status, reviewer_note),
        )
        conn.commit()

    return current_row
