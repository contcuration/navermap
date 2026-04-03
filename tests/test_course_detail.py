from pathlib import Path

from fastapi.testclient import TestClient

from app import create_app


def test_course_detail_renders_course_fields(test_db_path):
    client = TestClient(create_app(test_db_path))

    response = client.get("/courses/1")

    assert response.status_code == 200
    assert "탄천 파크골프장" in response.text
    assert "서울" in response.text
    assert "강남구" in response.text
    assert "27" in response.text
    assert "https://parkgolflist.com/seoul/" in response.text


def test_course_detail_shows_notice_when_database_is_missing(tmp_path: Path):
    client = TestClient(create_app(tmp_path / "missing.db"))

    response = client.get("/courses/1")

    assert response.status_code == 200
    assert "파크골프 데이터베이스가 아직 준비되지 않았습니다." in response.text


def test_course_detail_returns_404_for_unknown_course(test_db_path):
    client = TestClient(create_app(test_db_path))

    response = client.get("/courses/999")

    assert response.status_code == 404
