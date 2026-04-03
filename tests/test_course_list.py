from fastapi.testclient import TestClient

from app import create_app
from db import fetch_featured_courses


def test_course_list_renders_all_courses(test_db_path):
    client = TestClient(create_app(test_db_path))

    response = client.get("/courses")

    assert response.status_code == 200
    assert "파크골프장 찾기" in response.text
    assert "탄천 파크골프장" in response.text
    assert "하남 미사 파크골프장" in response.text
    assert "해운대 파크골프장" in response.text


def test_course_list_filters_by_region_and_name(test_db_path):
    client = TestClient(create_app(test_db_path))

    response = client.get("/courses?region=부산&q=해운대")

    assert response.status_code == 200
    assert "해운대 파크골프장" in response.text
    assert "탄천 파크골프장" not in response.text
    assert "하남 미사 파크골프장" not in response.text


def test_course_list_sorts_by_holes_desc(test_db_path):
    client = TestClient(create_app(test_db_path))

    response = client.get("/courses?sort=holes_desc")

    assert response.status_code == 200
    assert response.text.index("하남 미사 파크골프장") < response.text.index(
        "양평 쉬자파크 파크골프장"
    )


def test_course_list_falls_back_to_default_sort_for_unknown_sort(test_db_path):
    client = TestClient(create_app(test_db_path))

    response = client.get("/courses?sort=unknown_sort")

    assert response.status_code == 200
    assert response.text.index("안양천 파크골프장") < response.text.index(
        "탄천 파크골프장"
    )


def test_course_list_shows_empty_state_when_no_match(test_db_path):
    client = TestClient(create_app(test_db_path))

    response = client.get("/courses?region=제주&q=없는구장")

    assert response.status_code == 200
    assert "조건에 맞는 파크골프장이 없습니다." in response.text


def test_fetch_featured_courses_orders_by_holes_desc(test_db_path):
    rows = fetch_featured_courses(test_db_path, limit=4)

    assert [row["holes"] for row in rows] == [36, 27, 27, 18]
    assert rows[0]["name"] == "하남 미사 파크골프장"


def test_fetch_featured_courses_respects_limit(test_db_path):
    rows = fetch_featured_courses(test_db_path, limit=2)

    assert len(rows) == 2
