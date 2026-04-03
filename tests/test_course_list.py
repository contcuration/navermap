from bs4 import BeautifulSoup
from fastapi.testclient import TestClient

from app import create_app
from db import fetch_featured_courses


def _get_result_card_names(html: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    results = soup.select(".fo-results .course-card-redesigned h3")
    return [node.get_text(strip=True) for node in results]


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
    result_names = _get_result_card_names(response.text)

    assert response.status_code == 200
    assert result_names == ["해운대 파크골프장"]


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
    result_names = _get_result_card_names(response.text)

    assert response.status_code == 200
    assert result_names.index("안양천 파크골프장") < result_names.index("탄천 파크골프장")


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


def test_course_list_renders_hybrid_sections_and_quick_links(test_db_path):
    client = TestClient(create_app(test_db_path))

    response = client.get("/courses")

    assert response.status_code == 200
    assert "도심부터 강변까지 한 번에 찾기" in response.text
    assert "빠른 탐색" in response.text
    assert "지금 많이 보는 구장" in response.text
    assert 'href="/courses?region=서울"' in response.text
    assert 'href="/courses?region=경기"' in response.text
    assert 'href="/courses?sort=holes_desc"' in response.text


def test_course_list_shows_redesigned_db_missing_state(tmp_path):
    missing_db_path = tmp_path / "missing.db"
    client = TestClient(create_app(missing_db_path))

    response = client.get("/courses")

    assert response.status_code == 200
    assert "파크골프 데이터를 준비하는 중입니다." in response.text
    assert "추천 구장과 탐색 화면을 이곳에서 바로 볼 수 있습니다." in response.text
    assert "load_csv_to_db()" in response.text


def test_course_list_keeps_results_section_when_no_match(test_db_path):
    client = TestClient(create_app(test_db_path))

    response = client.get("/courses?region=제주&q=없는구장")

    assert response.status_code == 200
    assert "검색 결과" in response.text
    assert "조건에 맞는 파크골프장이 없습니다." in response.text
    assert "다른 지역이나 검색어로 다시 찾아보세요." in response.text


def test_course_list_renders_featured_courses_before_results_grid(test_db_path):
    client = TestClient(create_app(test_db_path))

    response = client.get("/courses")

    assert response.status_code == 200
    assert "하남 미사 파크골프장" in response.text
    assert "탄천 파크골프장" in response.text
    assert "검색 결과" in response.text
