from fastapi.testclient import TestClient

from app import create_app
from db import get_connection


def test_admin_corrections_list_renders_seeded_requests(test_db_path):
    client = TestClient(create_app(test_db_path))

    response = client.get("/admin/corrections")

    assert response.status_code == 200
    assert "정정 요청 목록" in response.text
    assert "탄천 파크골프장" in response.text
    assert "연락처 변경" in response.text
    assert "검토중" in response.text


def test_admin_corrections_list_orders_newest_first(test_db_path):
    client = TestClient(create_app(test_db_path))

    response = client.get("/admin/corrections")

    first_row_index = response.text.index("월드컵공원 파크골프장")
    later_row_index = response.text.index("탄천 파크골프장")

    assert first_row_index < later_row_index


def test_admin_correction_detail_renders_requested_change(test_db_path):
    client = TestClient(create_app(test_db_path))

    response = client.get("/admin/corrections/1")

    assert response.status_code == 200
    assert "요청 상세" in response.text
    assert "탄천 파크골프장" in response.text
    assert "연락처 변경" in response.text
    assert "02-1234-5678" in response.text
    assert "점주" in response.text


def test_admin_correction_detail_returns_404_for_unknown_request(test_db_path):
    client = TestClient(create_app(test_db_path))

    response = client.get("/admin/corrections/999")

    assert response.status_code == 404


def test_admin_corrections_filters_by_status(test_db_path):
    client = TestClient(create_app(test_db_path))

    response = client.get("/admin/corrections?status=검토중")

    assert response.status_code == 200
    assert "안양천 파크골프장" in response.text
    assert "탄천 파크골프장" not in response.text


def test_admin_corrections_filters_by_request_type_and_field_name(test_db_path):
    client = TestClient(create_app(test_db_path))

    response = client.get("/admin/corrections?request_type=운영시간 수정&field_name=hours")

    assert response.status_code == 200
    assert "여의도한강공원 파크골프장" in response.text
    assert "탄천 파크골프장" not in response.text
    assert "안양천 파크골프장" not in response.text


def test_admin_correction_detail_updates_status_and_saves_history(test_db_path):
    client = TestClient(create_app(test_db_path))

    response = client.post(
        "/admin/corrections/1/status",
        data={
            "status": "승인",
            "reviewer_note": "공식 홈페이지 공지로 확인 완료",
        },
        follow_redirects=False,
    )

    assert response.status_code == 303
    assert response.headers["location"] == "/admin/corrections/1"

    with get_connection(test_db_path) as conn:
        updated = conn.execute(
            "SELECT status, reviewer_note FROM correction_requests WHERE id = 1"
        ).fetchone()
        log_row = conn.execute(
            """
            SELECT old_status, new_status, reviewer_note
            FROM correction_request_logs
            WHERE correction_request_id = 1
            ORDER BY id DESC
            LIMIT 1
            """
        ).fetchone()

    assert updated["status"] == "승인"
    assert updated["reviewer_note"] == "공식 홈페이지 공지로 확인 완료"
    assert log_row["old_status"] == "접수"
    assert log_row["new_status"] == "승인"


def test_admin_correction_detail_rejects_invalid_status_value(test_db_path):
    client = TestClient(create_app(test_db_path))

    response = client.post(
        "/admin/corrections/1/status",
        data={"status": "보류", "reviewer_note": "허용되지 않은 상태"},
    )

    assert response.status_code == 400
