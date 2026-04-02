# Parkgolf List And Admin Management Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a public parkgolf course list/search page plus admin filtering and status-management flows with history logging.

**Architecture:** Keep the current FastAPI + Jinja structure and extend the existing `app.py`, `db.py`, `seed.py`, templates, and tests. Public browsing stays query-string driven with server-rendered filtering and sorting, while admin status changes happen on the detail page through a POST form that updates `correction_requests` and appends rows to `correction_request_logs`. This phase does not automatically write approved changes back to `courses`.

**Tech Stack:** Python 3.14, FastAPI, Jinja2, sqlite3, pytest, FastAPI TestClient, uvicorn

---

## File Map

- Modify: `requirements.txt` - add `python-multipart` for FastAPI form handling
- Modify: `app.py` - add `/courses` list route, admin filter handling, admin status-update POST route
- Modify: `db.py` - add course list queries, admin filter queries, log queries, and status update helper
- Modify: `seed.py` - guarantee `correction_request_logs` exists during app startup
- Modify: `templates/base.html` - point navigation to the public list page
- Create: `templates/course_list.html` - public list/search page
- Modify: `templates/admin_corrections.html` - add filter form above the existing table
- Modify: `templates/admin_correction_detail.html` - add status form and history list
- Modify: `static/site.css` - add list cards, filter forms, admin history styles
- Modify: `tests/conftest.py` - expand `courses` fixture for cross-region filtering and sorting tests
- Create: `tests/test_course_list.py` - public list/search route coverage
- Modify: `tests/test_admin_corrections.py` - admin filter and status-update coverage
- Modify: `tests/test_seed.py` - assert the new log table is created
- Modify: `README_parkgolf.md` - document the new list/search page and admin management flow

### Task 1: Add the Public Course List, Search, and Sort Page

**Files:**
- Modify: `tests/conftest.py`
- Create: `tests/test_course_list.py`
- Modify: `db.py`
- Modify: `app.py`
- Modify: `templates/base.html`
- Create: `templates/course_list.html`
- Modify: `static/site.css`

- [ ] **Step 1: Write the failing public list tests**

```python
# tests/test_course_list.py
from fastapi.testclient import TestClient

from app import create_app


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
    assert response.text.index("하남 미사 파크골프장") < response.text.index("양평 쉬자파크 파크골프장")


def test_course_list_falls_back_to_default_sort_for_unknown_sort(test_db_path):
    client = TestClient(create_app(test_db_path))

    response = client.get("/courses?sort=unknown_sort")

    assert response.status_code == 200
    assert response.text.index("안양천 파크골프장") < response.text.index("탄천 파크골프장")


def test_course_list_shows_empty_state_when_no_match(test_db_path):
    client = TestClient(create_app(test_db_path))

    response = client.get("/courses?region=제주&q=없는구장")

    assert response.status_code == 200
    assert "조건에 맞는 파크골프장이 없습니다." in response.text
```

- [ ] **Step 2: Run the public list tests to verify they fail**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_course_list.py -v`  
Expected: FAIL with `404 != 200` for `GET /courses`

- [ ] **Step 3: Write the expanded fixture, course list query helpers, route, template, and CSS**

```python
# tests/conftest.py
import sqlite3
from pathlib import Path

import pytest


@pytest.fixture
def test_db_path(tmp_path: Path) -> Path:
    db_path = tmp_path / "parkgolf.db"
    connection = sqlite3.connect(db_path)
    connection.executescript(
        """
        CREATE TABLE courses (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT NOT NULL,
            region     TEXT,
            city       TEXT,
            address    TEXT,
            phone      TEXT,
            hours      TEXT,
            price      TEXT,
            homepage   TEXT,
            holes      INTEGER,
            map_url    TEXT,
            source_url TEXT,
            created_at TEXT DEFAULT (datetime('now','localtime'))
        );

        INSERT INTO courses (name, region, city, address, phone, hours, homepage, holes, source_url)
        VALUES
            ('탄천 파크골프장', '서울', '강남구', '서울 강남구 수서동', '', '', '', 27, 'https://parkgolflist.com/seoul/'),
            ('안양천 파크골프장', '서울', '구로구', '서울 구로구 오류동', '', '', '', 18, 'https://parkgolflist.com/seoul/'),
            ('하남 미사 파크골프장', '경기', '하남시', '경기 하남시 미사동', '', '', '', 36, 'https://parkgolflist.com/gyeonggi/'),
            ('양평 쉬자파크 파크골프장', '경기', '양평군', '경기 양평군 양평읍', '', '', '', 9, 'https://parkgolflist.com/gyeonggi/'),
            ('해운대 파크골프장', '부산', '해운대구', '부산 해운대구 우동', '', '', '', 18, 'https://parkgolflist.com/busan/'),
            ('삼락 파크골프장', '부산', '사상구', '부산 사상구 삼락동', '', '', '', 27, 'https://parkgolflist.com/busan/');
        """
    )
    connection.commit()
    connection.close()
    return db_path
```

```python
# db.py
ALLOWED_COURSE_SORTS = {
    "name_asc": "name COLLATE NOCASE ASC, id ASC",
    "region_asc": "region COLLATE NOCASE ASC, city COLLATE NOCASE ASC, name COLLATE NOCASE ASC",
    "holes_desc": "CASE WHEN holes IS NULL THEN 1 ELSE 0 END, holes DESC, name COLLATE NOCASE ASC",
}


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
```

```python
# app.py
from db import (
    DB_PATH,
    ALLOWED_COURSE_SORTS,
    database_exists,
    fetch_correction_request,
    fetch_correction_requests,
    fetch_course,
    fetch_courses,
    fetch_regions,
)


@app.get("/courses", response_class=HTMLResponse)
def course_list(
    request: Request,
    region: str = "",
    q: str = "",
    sort: str = "name_asc",
):
    normalized_sort = sort if sort in ALLOWED_COURSE_SORTS else "name_asc"

    if not database_exists(app.state.db_path):
        return templates.TemplateResponse(
            request=request,
            name="course_list.html",
            context={
                "page_title": "파크골프장 찾기",
                "courses": [],
                "regions": [],
                "filters": {"region": region, "q": q, "sort": normalized_sort},
                "db_missing": True,
            },
        )

    return templates.TemplateResponse(
        request=request,
        name="course_list.html",
        context={
            "page_title": "파크골프장 찾기",
            "courses": [dict(row) for row in fetch_courses(app.state.db_path, region=region, query=q, sort=normalized_sort)],
            "regions": fetch_regions(app.state.db_path),
            "filters": {"region": region, "q": q, "sort": normalized_sort},
            "db_missing": False,
        },
    )
```

```html
<!-- templates/base.html -->
<a class="brand" href="/courses">Parkgolf Map</a>
<nav class="site-nav">
  <a href="/courses">공개 목록</a>
  <a href="/admin/corrections">운영 요청</a>
</nav>
```

```html
<!-- templates/course_list.html -->
{% extends "base.html" %}

{% block content %}
  <section class="page-head">
    <p class="eyebrow">공개 화면</p>
    <h1>파크골프장 찾기</h1>
    <p class="lead">지역, 이름, 정렬 조건으로 원하는 구장을 빠르게 찾을 수 있습니다.</p>
  </section>

  {% if db_missing %}
    <section class="empty-state">
      <p class="eyebrow">데이터 준비 전</p>
      <h2>파크골프 데이터베이스가 아직 준비되지 않았습니다.</h2>
      <p><code>load_csv_to_db()</code> 실행 후 다시 확인해 주세요.</p>
    </section>
  {% else %}
    <section class="filter-card">
      <form class="filter-form" method="get" action="/courses">
        <label>
          <span>지역</span>
          <select name="region">
            <option value="">전체 지역</option>
            {% for region_name in regions %}
              <option value="{{ region_name }}" {% if filters.region == region_name %}selected{% endif %}>{{ region_name }}</option>
            {% endfor %}
          </select>
        </label>

        <label>
          <span>이름 검색</span>
          <input type="text" name="q" value="{{ filters.q }}" placeholder="예: 탄천">
        </label>

        <label>
          <span>정렬</span>
          <select name="sort">
            <option value="name_asc" {% if filters.sort == "name_asc" %}selected{% endif %}>이름순</option>
            <option value="region_asc" {% if filters.sort == "region_asc" %}selected{% endif %}>지역순</option>
            <option value="holes_desc" {% if filters.sort == "holes_desc" %}selected{% endif %}>홀 수 높은 순</option>
          </select>
        </label>

        <div class="filter-actions">
          <button type="submit">검색</button>
          <a href="/courses">초기화</a>
        </div>
      </form>
    </section>

    {% if courses %}
      <section class="course-list-grid">
        {% for course in courses %}
          <article class="course-card">
            <p class="eyebrow">{{ course.region }} · {{ course.city }}</p>
            <h2>{{ course.name }}</h2>
            <p class="course-address">{{ course.address or "정보 없음" }}</p>
            <p class="course-meta">홀 수: {{ course.holes or "정보 없음" }}</p>
            <a class="course-link" href="/courses/{{ course.id }}">상세 보기</a>
          </article>
        {% endfor %}
      </section>
    {% else %}
      <section class="empty-state">
        <p class="eyebrow">검색 결과</p>
        <h2>조건에 맞는 파크골프장이 없습니다.</h2>
        <p>지역, 검색어, 정렬 조건을 다시 조정해 보세요.</p>
      </section>
    {% endif %}
  {% endif %}
{% endblock %}
```

```css
/* static/site.css - append */
.filter-card {
  background: var(--panel);
  border: 1px solid var(--line);
  border-radius: 24px;
  box-shadow: 0 12px 40px rgba(30, 50, 20, 0.08);
  padding: 24px;
  margin-bottom: 20px;
}

.filter-form {
  display: grid;
  gap: 16px;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  align-items: end;
}

.filter-form label {
  display: grid;
  gap: 8px;
}

.filter-form span {
  font-size: 0.85rem;
  color: var(--muted);
}

.filter-form input,
.filter-form select,
.filter-actions button,
.filter-actions a {
  min-height: 44px;
  border-radius: 14px;
  border: 1px solid var(--line);
  padding: 0 14px;
  font: inherit;
}

.filter-actions {
  display: flex;
  gap: 10px;
}

.filter-actions button,
.filter-actions a {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  text-decoration: none;
  background: #ffffff;
}

.course-list-grid {
  display: grid;
  gap: 16px;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
}

.course-card {
  background: var(--panel);
  border: 1px solid var(--line);
  border-radius: 24px;
  padding: 24px;
  box-shadow: 0 12px 40px rgba(30, 50, 20, 0.08);
}

.course-address {
  color: var(--muted);
}

.course-meta {
  font-weight: 700;
}

.course-link {
  display: inline-flex;
  margin-top: 8px;
  text-decoration: none;
  font-weight: 700;
}
```

- [ ] **Step 4: Run the public list tests to verify they pass**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_course_list.py -v`  
Expected: PASS with `5 passed`

- [ ] **Step 5: Commit the public list/search page**

```bash
git add tests/conftest.py tests/test_course_list.py db.py app.py templates/base.html templates/course_list.html static/site.css
git commit -m "feat: add parkgolf course list and search page"
```

### Task 2: Add Filtering to the Admin Corrections List

**Files:**
- Modify: `tests/test_admin_corrections.py`
- Modify: `db.py`
- Modify: `app.py`
- Modify: `templates/admin_corrections.html`
- Modify: `static/site.css`

- [ ] **Step 1: Write the failing admin filter tests**

```python
# tests/test_admin_corrections.py - add these tests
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
    assert "연락처 변경" not in response.text
    assert "홈페이지 변경" not in response.text
```

- [ ] **Step 2: Run the admin filter tests to verify they fail**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_admin_corrections.py -v`  
Expected: FAIL because the list still renders unfiltered rows

- [ ] **Step 3: Implement filtered admin queries, route parameter handling, template filters, and CSS**

```python
# db.py
def fetch_correction_filter_options(db_path: str | Path) -> dict[str, list[str]]:
    with get_connection(db_path) as conn:
        request_types = [
            row["request_type"]
            for row in conn.execute(
                "SELECT DISTINCT request_type FROM correction_requests ORDER BY request_type COLLATE NOCASE ASC"
            ).fetchall()
        ]
        field_names = [
            row["field_name"]
            for row in conn.execute(
                "SELECT DISTINCT field_name FROM correction_requests ORDER BY field_name COLLATE NOCASE ASC"
            ).fetchall()
        ]

    return {
        "statuses": ["접수", "검토중", "추가확인필요", "승인", "반려"],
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
            f"""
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
            {where_sql}
            ORDER BY correction_requests.created_at DESC, correction_requests.id DESC
            """,
            params,
        ).fetchall()
```

```python
# app.py
from db import (
    DB_PATH,
    ALLOWED_COURSE_SORTS,
    database_exists,
    fetch_correction_filter_options,
    fetch_correction_request,
    fetch_correction_requests,
    fetch_course,
    fetch_courses,
    fetch_regions,
)


@app.get("/admin/corrections", response_class=HTMLResponse)
def admin_corrections(
    request: Request,
    status: str = "",
    request_type: str = "",
    field_name: str = "",
):
    requests_data = []
    options = {"statuses": [], "request_types": [], "field_names": []}

    if database_exists(app.state.db_path):
        requests_data = [
            dict(row)
            for row in fetch_correction_requests(
                app.state.db_path,
                status=status,
                request_type=request_type,
                field_name=field_name,
            )
        ]
        options = fetch_correction_filter_options(app.state.db_path)

    return templates.TemplateResponse(
        request=request,
        name="admin_corrections.html",
        context={
            "page_title": "정정 요청 목록",
            "requests": requests_data,
            "filter_options": options,
            "filters": {
                "status": status,
                "request_type": request_type,
                "field_name": field_name,
            },
        },
    )
```

```html
<!-- templates/admin_corrections.html -->
{% extends "base.html" %}

{% block content %}
  <section class="page-head">
    <p class="eyebrow">운영 화면</p>
    <h1>정정 요청 목록</h1>
    <p class="lead">점주와 사용자가 보낸 요청을 조건별로 좁혀 확인합니다.</p>
  </section>

  <section class="filter-card">
    <form class="filter-form" method="get" action="/admin/corrections">
      <label>
        <span>상태</span>
        <select name="status">
          <option value="">전체 상태</option>
          {% for value in filter_options.statuses %}
            <option value="{{ value }}" {% if filters.status == value %}selected{% endif %}>{{ value }}</option>
          {% endfor %}
        </select>
      </label>

      <label>
        <span>요청 유형</span>
        <select name="request_type">
          <option value="">전체 유형</option>
          {% for value in filter_options.request_types %}
            <option value="{{ value }}" {% if filters.request_type == value %}selected{% endif %}>{{ value }}</option>
          {% endfor %}
        </select>
      </label>

      <label>
        <span>수정 필드</span>
        <select name="field_name">
          <option value="">전체 필드</option>
          {% for value in filter_options.field_names %}
            <option value="{{ value }}" {% if filters.field_name == value %}selected{% endif %}>{{ value }}</option>
          {% endfor %}
        </select>
      </label>

      <div class="filter-actions">
        <button type="submit">필터 적용</button>
        <a href="/admin/corrections">초기화</a>
      </div>
    </form>
  </section>

  {% if requests %}
    <section class="table-card">
      <table class="data-table">
        <thead>
          <tr>
            <th>ID</th>
            <th>접수일</th>
            <th>구장명</th>
            <th>요청 유형</th>
            <th>필드</th>
            <th>상태</th>
            <th>연락처</th>
          </tr>
        </thead>
        <tbody>
          {% for item in requests %}
            <tr>
              <td><a href="/admin/corrections/{{ item.id }}">#{{ item.id }}</a></td>
              <td>{{ item.created_at }}</td>
              <td>{{ item.course_name }}</td>
              <td>{{ item.request_type }}</td>
              <td>{{ item.field_name }}</td>
              <td><span class="badge" data-status="{{ item.status }}">{{ item.status }}</span></td>
              <td>{{ item.requester_contact or "정보 없음" }}</td>
            </tr>
          {% endfor %}
        </tbody>
      </table>
    </section>
  {% else %}
    <section class="empty-state">
      <p class="eyebrow">운영 화면</p>
      <h2>조건에 맞는 정정 요청이 없습니다.</h2>
      <p>상태, 요청 유형, 수정 필드를 다시 조정해 보세요.</p>
    </section>
  {% endif %}
{% endblock %}
```

- [ ] **Step 4: Run the admin filter tests to verify they pass**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_admin_corrections.py -v`  
Expected: PASS with the two new filter tests included

- [ ] **Step 5: Commit the admin filtering changes**

```bash
git add tests/test_admin_corrections.py db.py app.py templates/admin_corrections.html static/site.css
git commit -m "feat: add admin correction list filters"
```

### Task 3: Add Admin Status Updates, Reviewer Notes, and History Logs

**Files:**
- Modify: `requirements.txt`
- Modify: `seed.py`
- Modify: `db.py`
- Modify: `app.py`
- Modify: `templates/admin_correction_detail.html`
- Modify: `static/site.css`
- Modify: `tests/test_seed.py`
- Modify: `tests/test_admin_corrections.py`

- [ ] **Step 1: Write the failing log-table and status-update tests**

```python
# tests/test_seed.py - add this test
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
```

```python
# tests/test_admin_corrections.py - add these tests
from db import get_connection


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
```

- [ ] **Step 2: Run the status-update tests to verify they fail**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_seed.py tests/test_admin_corrections.py -v`  
Expected: FAIL because `correction_request_logs` does not exist and `POST /admin/corrections/1/status` is not implemented

- [ ] **Step 3: Add the log table schema, update helpers, POST route, detail form, and history UI**

```text
# requirements.txt - add one line
python-multipart
```

```python
# seed.py
CREATE_CORRECTION_REQUEST_LOGS_SQL = """
CREATE TABLE IF NOT EXISTS correction_request_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    correction_request_id INTEGER NOT NULL,
    old_status TEXT,
    new_status TEXT NOT NULL,
    reviewer_note TEXT,
    changed_at TEXT DEFAULT (datetime('now','localtime'))
)
"""


def initialize_database(db_path: str | Path) -> int:
    inserted = 0

    with get_connection(db_path) as conn:
        conn.execute(CREATE_CORRECTION_REQUESTS_SQL)
        conn.execute(CREATE_CORRECTION_REQUEST_LOGS_SQL)
        course_rows = conn.execute(
            "SELECT id FROM courses ORDER BY id LIMIT 4"
        ).fetchall()

        for course_row, sample in zip(course_rows, SAMPLE_REQUESTS):
            existing = conn.execute(
                """
                SELECT 1
                FROM correction_requests
                WHERE course_id = ? AND field_name = ? AND requested_value = ?
                """,
                (
                    course_row["id"],
                    sample["field_name"],
                    sample["requested_value"],
                ),
            ).fetchone()

            if existing:
                continue

            conn.execute(
                """
                INSERT INTO correction_requests (
                    course_id,
                    request_type,
                    field_name,
                    current_value,
                    requested_value,
                    reason,
                    requester_name,
                    requester_contact,
                    relationship_to_course,
                    evidence_url,
                    evidence_note,
                    status,
                    reviewer_note,
                    created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    course_row["id"],
                    sample["request_type"],
                    sample["field_name"],
                    sample["current_value"],
                    sample["requested_value"],
                    sample["reason"],
                    sample["requester_name"],
                    sample["requester_contact"],
                    sample["relationship_to_course"],
                    sample["evidence_url"],
                    sample["evidence_note"],
                    sample["status"],
                    sample["reviewer_note"],
                    sample["created_at"],
                ),
            )
            inserted += 1

        conn.commit()

    return inserted
```

```python
# db.py
ALLOWED_CORRECTION_STATUSES = ("접수", "검토중", "추가확인필요", "승인", "반려")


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
```

```python
# app.py
from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from db import (
    ALLOWED_CORRECTION_STATUSES,
    ALLOWED_COURSE_SORTS,
    database_exists,
    fetch_correction_filter_options,
    fetch_correction_request,
    fetch_correction_request_logs,
    fetch_correction_requests,
    fetch_course,
    fetch_courses,
    fetch_regions,
    update_correction_request_status,
)


@app.get("/admin/corrections/{request_id}", response_class=HTMLResponse)
def admin_correction_detail(request: Request, request_id: int):
    if not database_exists(app.state.db_path):
        raise HTTPException(status_code=404, detail="Correction request not found")

    correction = fetch_correction_request(app.state.db_path, request_id)
    if correction is None:
        raise HTTPException(status_code=404, detail="Correction request not found")

    return templates.TemplateResponse(
        request=request,
        name="admin_correction_detail.html",
        context={
            "page_title": f"정정 요청 #{correction['id']}",
            "correction": dict(correction),
            "status_options": ALLOWED_CORRECTION_STATUSES,
            "history_rows": [
                dict(row) for row in fetch_correction_request_logs(app.state.db_path, request_id)
            ],
        },
    )


@app.post("/admin/corrections/{request_id}/status")
def admin_correction_status_update(
    request_id: int,
    status: str = Form(...),
    reviewer_note: str = Form(""),
):
    if status not in ALLOWED_CORRECTION_STATUSES:
        raise HTTPException(status_code=400, detail="Invalid correction status")

    previous = update_correction_request_status(
        app.state.db_path,
        request_id=request_id,
        new_status=status,
        reviewer_note=reviewer_note.strip(),
    )
    if previous is None:
        raise HTTPException(status_code=404, detail="Correction request not found")

    return RedirectResponse(
        url=f"/admin/corrections/{request_id}",
        status_code=303,
    )
```

```html
<!-- templates/admin_correction_detail.html -->
{% extends "base.html" %}

{% block content %}
  <section class="page-head">
    <p class="eyebrow">운영 화면</p>
    <h1>요청 상세</h1>
    <p class="lead">{{ correction.course_name }}에 대한 정정 요청을 검토합니다.</p>
  </section>

  <section class="detail-grid">
    <article class="info-card">
      <h2>대상 구장</h2>
      <dl>
        <div><dt>구장명</dt><dd>{{ correction.course_name }}</dd></div>
        <div><dt>지역</dt><dd>{{ correction.course_region }} · {{ correction.course_city }}</dd></div>
        <div><dt>주소</dt><dd>{{ correction.course_address or "정보 없음" }}</dd></div>
      </dl>
    </article>

    <article class="info-card">
      <h2>요청 정보</h2>
      <dl>
        <div><dt>요청 유형</dt><dd>{{ correction.request_type }}</dd></div>
        <div><dt>수정 필드</dt><dd>{{ correction.field_name }}</dd></div>
        <div><dt>상태</dt><dd><span class="badge" data-status="{{ correction.status }}">{{ correction.status }}</span></dd></div>
        <div><dt>접수일</dt><dd>{{ correction.created_at }}</dd></div>
      </dl>
    </article>
  </section>

  <section class="comparison-grid">
    <article class="info-card">
      <h2>현재 값</h2>
      <p class="value-block">{{ correction.current_value or "정보 없음" }}</p>
    </article>

    <article class="info-card">
      <h2>요청 값</h2>
      <p class="value-block">{{ correction.requested_value or "정보 없음" }}</p>
    </article>
  </section>

  <section class="detail-grid">
    <article class="info-card">
      <h2>요청자</h2>
      <dl>
        <div><dt>이름</dt><dd>{{ correction.requester_name or "정보 없음" }}</dd></div>
        <div><dt>연락처</dt><dd>{{ correction.requester_contact or "정보 없음" }}</dd></div>
        <div><dt>관계</dt><dd>{{ correction.relationship_to_course or "정보 없음" }}</dd></div>
      </dl>
    </article>

    <article class="info-card">
      <h2>처리</h2>
      <form class="status-form" method="post" action="/admin/corrections/{{ correction.id }}/status">
        <label>
          <span>상태</span>
          <select name="status">
            {% for value in status_options %}
              <option value="{{ value }}" {% if correction.status == value %}selected{% endif %}>{{ value }}</option>
            {% endfor %}
          </select>
        </label>
        <label>
          <span>처리 메모</span>
          <textarea name="reviewer_note" rows="4" placeholder="예: 공식 홈페이지 공지 확인 완료">{{ correction.reviewer_note or "" }}</textarea>
        </label>
        <button type="submit">상태 저장</button>
      </form>
    </article>
  </section>

  <section class="info-card history-card">
    <h2>상태 변경 이력</h2>
    {% if history_rows %}
      <ul class="history-list">
        {% for item in history_rows %}
          <li>
            <strong>{{ item.old_status or "없음" }} → {{ item.new_status }}</strong>
            <span>{{ item.changed_at }}</span>
            <p>{{ item.reviewer_note or "메모 없음" }}</p>
          </li>
        {% endfor %}
      </ul>
    {% else %}
      <p>아직 상태 변경 이력이 없습니다.</p>
    {% endif %}
  </section>
{% endblock %}
```

```css
/* static/site.css - append */
.status-form {
  display: grid;
  gap: 14px;
}

.status-form label {
  display: grid;
  gap: 8px;
}

.status-form textarea,
.status-form select,
.status-form button {
  border: 1px solid var(--line);
  border-radius: 14px;
  padding: 12px 14px;
  font: inherit;
}

.history-card {
  margin-top: 16px;
}

.history-list {
  list-style: none;
  padding: 0;
  margin: 0;
  display: grid;
  gap: 12px;
}

.history-list li {
  padding: 14px 16px;
  border-radius: 16px;
  background: #f4f8ec;
}

.history-list span {
  display: block;
  color: var(--muted);
  font-size: 0.9rem;
  margin-top: 4px;
}

.history-list p {
  margin: 8px 0 0;
}
```

- [ ] **Step 4: Install the new form dependency and run the status-update tests**

Run: `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`  
Expected: `python-multipart` installs successfully

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_seed.py tests/test_admin_corrections.py -v`  
Expected: PASS with the new log-table and status-update tests included

- [ ] **Step 5: Commit the admin status-management flow**

```bash
git add requirements.txt seed.py db.py app.py templates/admin_correction_detail.html static/site.css tests/test_seed.py tests/test_admin_corrections.py
git commit -m "feat: add admin correction status management"
```

### Task 4: Update Documentation and Run Final Verification

**Files:**
- Modify: `README_parkgolf.md`
- Verify: `tests/test_course_list.py`
- Verify: `tests/test_admin_corrections.py`
- Verify: `tests/test_seed.py`
- Verify: `tests/test_course_detail.py`
- Verify: `tests/test_collector.py`

- [ ] **Step 1: Update the README with the new list/search and admin-management URLs**

```markdown
## 웹 페이지 실행

### 4. 확인 URL
- 공개 목록: `http://127.0.0.1:8000/courses`
- 공개 상세: `http://127.0.0.1:8000/courses/1`
- 운영 요청 목록: `http://127.0.0.1:8000/admin/corrections`
- 운영 요청 상세: `http://127.0.0.1:8000/admin/corrections/1`

### 목록/검색 사용법
- `region`으로 지역을 고를 수 있습니다.
- `q`로 파크골프장 이름을 검색할 수 있습니다.
- `sort=name_asc|region_asc|holes_desc` 로 정렬할 수 있습니다.

### 운영자 상태 관리
- 요청 상세 페이지에서 상태를 변경할 수 있습니다.
- 처리 메모를 저장할 수 있습니다.
- 상태 변경 이력은 상세 페이지 하단에서 확인할 수 있습니다.
```

- [ ] **Step 2: Run the full test suite**

Run: `.\.venv\Scripts\python.exe -m pytest -v`  
Expected: PASS with all existing tests plus the new public list and admin status tests

- [ ] **Step 3: Run a smoke test against the real database**

Run: `.\.venv\Scripts\python.exe -c "from parkgolf_collector import load_csv_to_db; load_csv_to_db()"`
Expected: `[완료] 376개 적재 완료 - parkgolf.db`

Run:

```powershell
$proc = Start-Process -FilePath '.\.venv\Scripts\python.exe' `
  -ArgumentList '-m','uvicorn','app:app','--host','127.0.0.1','--port','8000' `
  -WorkingDirectory 'C:\Users\L\.config\superpowers\worktrees\navermap\codex\parkgolf-pages' `
  -PassThru -WindowStyle Hidden
Start-Sleep -Seconds 3
try {
  (Invoke-WebRequest -Uri 'http://127.0.0.1:8000/courses?region=서울&q=탄천&sort=holes_desc' -UseBasicParsing).StatusCode
  (Invoke-WebRequest -Uri 'http://127.0.0.1:8000/admin/corrections?status=검토중' -UseBasicParsing).StatusCode
  (Invoke-WebRequest -Uri 'http://127.0.0.1:8000/admin/corrections/1' -UseBasicParsing).StatusCode
} finally {
  Stop-Process -Id $proc.Id -Force
}
```

Expected:

```text
200
200
200
```

- [ ] **Step 4: Commit the README and final verification-ready state**

```bash
git add README_parkgolf.md
git commit -m "docs: add course list and admin management usage"
```
