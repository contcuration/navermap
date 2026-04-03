from db import get_connection
from seed import initialize_database


def test_initialize_database_creates_seeded_correction_requests(test_db_path):
    inserted = initialize_database(test_db_path)

    with get_connection(test_db_path) as conn:
        count = conn.execute(
            "SELECT COUNT(*) AS count FROM correction_requests"
        ).fetchone()["count"]

    assert inserted == 4
    assert count == 4


def test_initialize_database_is_idempotent(test_db_path):
    initialize_database(test_db_path)
    inserted = initialize_database(test_db_path)

    with get_connection(test_db_path) as conn:
        rows = conn.execute(
            """
            SELECT course_id, field_name, requested_value
            FROM correction_requests
            ORDER BY id
            """
        ).fetchall()

    assert inserted == 0
    assert len(rows) == 4
    assert rows[0]["field_name"] == "phone"
    assert rows[0]["requested_value"] == "02-1234-5678"


def test_initialize_database_creates_correction_request_logs_table(test_db_path):
    initialize_database(test_db_path)

    with get_connection(test_db_path) as conn:
        row = conn.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table' AND name = 'correction_request_logs'
            """
        ).fetchone()

    assert row["name"] == "correction_request_logs"
