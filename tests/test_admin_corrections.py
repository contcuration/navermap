from fastapi.testclient import TestClient

from app import create_app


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
