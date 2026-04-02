# Parkgolf Pages Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a FastAPI web app that serves a parkgolf course detail page and admin correction request list/detail pages backed by SQLite.

**Architecture:** A small FastAPI app in root-level modules (`app.py`, `db.py`, `seed.py`) reads `parkgolf.db`, ensures `correction_requests` exists, and renders Jinja templates from `templates/`. Tests create temporary SQLite fixtures so routes and seeding logic are verified without needing a prebuilt local database.

**Tech Stack:** Python 3.x, FastAPI, Jinja2, sqlite3, pytest, FastAPI TestClient, uvicorn

---

## File Map

- Create: `requirements.txt` - project-wide Python dependencies for the collector and the new web app
- Create: `app.py` - FastAPI app factory, route handlers, template wiring, static mount
- Create: `db.py` - SQLite path resolution, connection helpers, read queries
- Create: `seed.py` - `correction_requests` schema creation and idempotent sample-data seeding
- Create: `templates/base.html` - shared shell for public/admin pages
- Create: `templates/course_detail.html` - parkgolf detail page
- Create: `templates/admin_corrections.html` - admin correction request list page
- Create: `templates/admin_correction_detail.html` - admin correction request detail page
- Create: `static/site.css` - shared visual styling for public/admin pages
- Create: `tests/conftest.py` - temporary SQLite fixture with sample `courses` rows
- Create: `tests/test_seed.py` - seeding and schema safety tests
- Create: `tests/test_course_detail.py` - public course-detail route tests
- Create: `tests/test_admin_corrections.py` - admin list/detail route tests
- Modify: `README_parkgolf.md` - add web app run instructions after implementation

### Task 1: Bootstrap SQLite Helpers and Correction Request Seeding

**Files:**
- Create: `requirements.txt`
- Create: `db.py`
- Create: `seed.py`
- Create: `tests/conftest.py`
- Create: `tests/test_seed.py`

- [ ] **Step 1: Write the failing seed tests**

```python
# tests/test_seed.py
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
```

- [ ] **Step 2: Run the seed tests to verify they fail**

Run: `python -m pytest tests/test_seed.py -v`  
Expected: FAIL with `ModuleNotFoundError` for `db` or `seed`

- [ ] **Step 3: Write the minimal DB helpers, seed logic, dependency file, and test fixture**

```text
# requirements.txt
beautifulsoup4
fastapi
httpx
jinja2
pandas
pytest
requests
uvicorn[standard]
```

```python
# db.py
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
```

```python
# seed.py
from __future__ import annotations

from pathlib import Path

from db import get_connection

CREATE_CORRECTION_REQUESTS_SQL = """
CREATE TABLE IF NOT EXISTS correction_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    course_id INTEGER NOT NULL,
    request_type TEXT NOT NULL,
    field_name TEXT NOT NULL,
    current_value TEXT,
    requested_value TEXT,
    reason TEXT,
    requester_name TEXT,
    requester_contact TEXT,
    relationship_to_course TEXT,
    evidence_url TEXT,
    evidence_note TEXT,
    status TEXT NOT NULL DEFAULT '접수',
    reviewer_note TEXT,
    created_at TEXT DEFAULT (datetime('now','localtime'))
)
"""

SAMPLE_REQUESTS = [
    {
        "request_type": "연락처 변경",
        "field_name": "phone",
        "current_value": "",
        "requested_value": "02-1234-5678",
        "reason": "대표번호가 바뀌어서 최신 번호로 수정이 필요합니다.",
        "requester_name": "탄천 파크골프장 운영팀",
        "requester_contact": "manager@tancheon.example",
        "relationship_to_course": "점주",
        "evidence_url": "https://example.com/tancheon-phone",
        "evidence_note": "공식 공지 페이지 참고",
        "status": "접수",
        "reviewer_note": "",
        "created_at": "2026-04-02 09:00:00",
    },
    {
        "request_type": "홈페이지 변경",
        "field_name": "homepage",
        "current_value": "",
        "requested_value": "https://anyangcheon.example.com",
        "reason": "기존 링크가 만료되어 새 홈페이지 주소로 교체해야 합니다.",
        "requester_name": "안양천 파크골프장",
        "requester_contact": "webmaster@anyangcheon.example",
        "relationship_to_course": "점주",
        "evidence_url": "https://example.com/anyangcheon-homepage",
        "evidence_note": "공식 홈페이지 오픈 공지",
        "status": "검토중",
        "reviewer_note": "공개된 도메인 연결 여부 확인 중",
        "created_at": "2026-04-02 10:00:00",
    },
    {
        "request_type": "운영시간 수정",
        "field_name": "hours",
        "current_value": "",
        "requested_value": "09:00-18:00",
        "reason": "동절기 종료로 운영시간이 변경되었습니다.",
        "requester_name": "여의도한강공원 시설팀",
        "requester_contact": "02-555-0003",
        "relationship_to_course": "관리자",
        "evidence_url": "",
        "evidence_note": "현장 안내판 사진 제출 예정",
        "status": "추가확인필요",
        "reviewer_note": "증빙 이미지 대기",
        "created_at": "2026-04-02 11:00:00",
    },
    {
        "request_type": "휴업 신고",
        "field_name": "status",
        "current_value": "정상 운영",
        "requested_value": "임시 휴업",
        "reason": "잔디 보수 공사로 2주간 휴장합니다.",
        "requester_name": "월드컵공원 파크골프장",
        "requester_contact": "facility@worldcuppark.example",
        "relationship_to_course": "점주",
        "evidence_url": "https://example.com/worldcuppark-notice",
        "evidence_note": "공원 공지사항 링크",
        "status": "승인",
        "reviewer_note": "공식 공지 확인 완료",
        "created_at": "2026-04-02 12:00:00",
    },
]


def initialize_database(db_path: str | Path) -> int:
    inserted = 0

    with get_connection(db_path) as conn:
        conn.execute(CREATE_CORRECTION_REQUESTS_SQL)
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
            ('여의도한강공원 파크골프장', '서울', '영등포구', '서울 영등포구 여의도동', '', '', '', 18, 'https://parkgolflist.com/seoul/'),
            ('월드컵공원 파크골프장', '서울', '마포구', '서울 마포구 상암동', '', '', '', 18, 'https://parkgolflist.com/seoul/');
        """
    )
    connection.commit()
    connection.close()
    return db_path
```

- [ ] **Step 4: Run the seed tests to verify they pass**

Run: `python -m pytest tests/test_seed.py -v`  
Expected: PASS with `2 passed`

- [ ] **Step 5: Commit the seed/bootstrap foundation**

```bash
git add requirements.txt db.py seed.py tests/conftest.py tests/test_seed.py
git commit -m "feat: bootstrap correction request schema and seed data"
```

### Task 2: Build the Public Parkgolf Course Detail Page

**Files:**
- Create: `app.py`
- Create: `templates/base.html`
- Create: `templates/course_detail.html`
- Create: `static/site.css`
- Create: `tests/test_course_detail.py`
- Modify: `db.py`

- [ ] **Step 1: Write the failing course-detail route tests**

```python
# tests/test_course_detail.py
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
```

- [ ] **Step 2: Run the course-detail tests to verify they fail**

Run: `python -m pytest tests/test_course_detail.py -v`  
Expected: FAIL with `ModuleNotFoundError: No module named 'app'`

- [ ] **Step 3: Implement the app factory, course query, shared template shell, detail template, and CSS**

```python
# db.py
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
```

```python
# app.py
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from db import DB_PATH, database_exists, fetch_course
from seed import initialize_database

templates = Jinja2Templates(directory="templates")


def create_app(db_path: str | Path | None = None) -> FastAPI:
    app = FastAPI(title="Parkgolf Pages")
    app.state.db_path = Path(db_path or DB_PATH)
    app.mount("/static", StaticFiles(directory="static"), name="static")

    if database_exists(app.state.db_path):
        initialize_database(app.state.db_path)

    @app.get("/courses/{course_id}", response_class=HTMLResponse)
    def course_detail(request: Request, course_id: int):
        if not database_exists(app.state.db_path):
            return templates.TemplateResponse(
                request=request,
                name="course_detail.html",
                context={
                    "page_title": "파크골프장 상세",
                    "course": None,
                    "db_missing": True,
                },
            )

        course = fetch_course(app.state.db_path, course_id)
        if course is None:
            raise HTTPException(status_code=404, detail="Course not found")

        return templates.TemplateResponse(
            request=request,
            name="course_detail.html",
            context={
                "page_title": f"{course['name']} | 파크골프장 상세",
                "course": dict(course),
                "db_missing": False,
            },
        )

    return app


app = create_app()
```

```html
<!-- templates/base.html -->
<!doctype html>
<html lang="ko">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{{ page_title }}</title>
    <link rel="stylesheet" href="{{ url_for('static', path='/site.css') }}">
  </head>
  <body>
    <header class="site-header">
      <div class="shell">
        <a class="brand" href="/courses/1">Parkgolf Map</a>
      </div>
    </header>
    <main class="shell">
      {% block content %}{% endblock %}
    </main>
  </body>
</html>
```

```html
<!-- templates/course_detail.html -->
{% extends "base.html" %}

{% block content %}
  {% if db_missing %}
    <section class="empty-state">
      <p class="eyebrow">데이터 준비 전</p>
      <h1>파크골프 데이터베이스가 아직 준비되지 않았습니다.</h1>
      <p><code>load_csv_to_db()</code> 실행 후 다시 확인해 주세요.</p>
    </section>
  {% else %}
    <section class="hero-card">
      <p class="eyebrow">{{ course.region }} · {{ course.city }}</p>
      <h1>{{ course.name }}</h1>
      <p class="lead">{{ course.address or "정보 없음" }}</p>
    </section>

    <section class="info-grid">
      <article class="info-card">
        <h2>기본 정보</h2>
        <dl>
          <div><dt>연락처</dt><dd>{{ course.phone or "정보 없음" }}</dd></div>
          <div><dt>운영시간</dt><dd>{{ course.hours or "정보 없음" }}</dd></div>
          <div><dt>홀 수</dt><dd>{{ course.holes or "정보 없음" }}</dd></div>
        </dl>
      </article>

      <article class="info-card">
        <h2>링크</h2>
        <dl>
          <div>
            <dt>홈페이지</dt>
            <dd>
              {% if course.homepage %}
                <a href="{{ course.homepage }}" target="_blank" rel="noreferrer">홈페이지 바로가기</a>
              {% else %}
                정보 없음
              {% endif %}
            </dd>
          </div>
          <div>
            <dt>원본 출처</dt>
            <dd>
              {% if course.source_url %}
                <a href="{{ course.source_url }}" target="_blank" rel="noreferrer">수집 원본 보기</a>
              {% else %}
                정보 없음
              {% endif %}
            </dd>
          </div>
        </dl>
      </article>
    </section>
  {% endif %}
{% endblock %}
```

```css
/* static/site.css */
:root {
  --bg-top: #edf6e7;
  --bg-bottom: #f9fbf4;
  --panel: rgba(255, 255, 255, 0.88);
  --ink: #17351d;
  --muted: #5a6f5d;
  --line: #d6e3d0;
  --accent: #5f8d4e;
  --accent-soft: #e4efd8;
}

* {
  box-sizing: border-box;
}

body {
  margin: 0;
  color: var(--ink);
  font-family: "Segoe UI", "Noto Sans KR", sans-serif;
  background: linear-gradient(180deg, var(--bg-top) 0%, var(--bg-bottom) 100%);
}

a {
  color: inherit;
}

.shell {
  width: min(1080px, calc(100% - 32px));
  margin: 0 auto;
}

.site-header {
  padding: 24px 0 12px;
}

.brand {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  text-decoration: none;
  font-weight: 800;
  letter-spacing: 0.02em;
}

.hero-card,
.info-card,
.empty-state {
  background: var(--panel);
  border: 1px solid var(--line);
  border-radius: 24px;
  box-shadow: 0 12px 40px rgba(30, 50, 20, 0.08);
}

.hero-card,
.empty-state {
  padding: 32px;
  margin: 18px 0 20px;
}

.info-grid {
  display: grid;
  gap: 16px;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
}

.info-card {
  padding: 24px;
}

.eyebrow {
  margin: 0 0 8px;
  color: var(--accent);
  font-size: 0.9rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.lead {
  color: var(--muted);
}

dl {
  margin: 0;
}

dl div {
  padding: 12px 0;
  border-bottom: 1px solid var(--line);
}

dl div:last-child {
  border-bottom: 0;
}

dt {
  font-size: 0.85rem;
  color: var(--muted);
  margin-bottom: 6px;
}

dd {
  margin: 0;
  font-weight: 600;
}
```

- [ ] **Step 4: Run the course-detail tests to verify they pass**

Run: `python -m pytest tests/test_course_detail.py -v`  
Expected: PASS with `3 passed`

- [ ] **Step 5: Commit the public detail page**

```bash
git add app.py db.py templates/base.html templates/course_detail.html static/site.css tests/test_course_detail.py
git commit -m "feat: add parkgolf course detail page"
```

### Task 3: Build the Admin Correction Request List Page

**Files:**
- Create: `templates/admin_corrections.html`
- Create: `tests/test_admin_corrections.py`
- Modify: `app.py`
- Modify: `db.py`
- Modify: `templates/base.html`
- Modify: `static/site.css`

- [ ] **Step 1: Write the failing admin-list tests**

```python
# tests/test_admin_corrections.py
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
```

- [ ] **Step 2: Run the admin-list tests to verify they fail**

Run: `python -m pytest tests/test_admin_corrections.py -v`  
Expected: FAIL with `404 != 200` for `/admin/corrections`

- [ ] **Step 3: Implement the corrections list query, route, template, and admin styling**

```python
# db.py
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
```

```python
# app.py
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from db import DB_PATH, database_exists, fetch_correction_requests, fetch_course
from seed import initialize_database

templates = Jinja2Templates(directory="templates")


def create_app(db_path: str | Path | None = None) -> FastAPI:
    app = FastAPI(title="Parkgolf Pages")
    app.state.db_path = Path(db_path or DB_PATH)
    app.mount("/static", StaticFiles(directory="static"), name="static")

    if database_exists(app.state.db_path):
        initialize_database(app.state.db_path)

    @app.get("/courses/{course_id}", response_class=HTMLResponse)
    def course_detail(request: Request, course_id: int):
        if not database_exists(app.state.db_path):
            return templates.TemplateResponse(
                request=request,
                name="course_detail.html",
                context={
                    "page_title": "파크골프장 상세",
                    "course": None,
                    "db_missing": True,
                },
            )

        course = fetch_course(app.state.db_path, course_id)
        if course is None:
            raise HTTPException(status_code=404, detail="Course not found")

        return templates.TemplateResponse(
            request=request,
            name="course_detail.html",
            context={
                "page_title": f"{course['name']} | 파크골프장 상세",
                "course": dict(course),
                "db_missing": False,
            },
        )

    @app.get("/admin/corrections", response_class=HTMLResponse)
    def admin_corrections(request: Request):
        requests_data = []

        if database_exists(app.state.db_path):
            requests_data = [
                dict(row) for row in fetch_correction_requests(app.state.db_path)
            ]

        return templates.TemplateResponse(
            request=request,
            name="admin_corrections.html",
            context={
                "page_title": "정정 요청 목록",
                "requests": requests_data,
            },
        )

    return app


app = create_app()
```

```html
<!-- templates/base.html -->
<!doctype html>
<html lang="ko">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{{ page_title }}</title>
    <link rel="stylesheet" href="{{ url_for('static', path='/site.css') }}">
  </head>
  <body>
    <header class="site-header">
      <div class="shell header-row">
        <a class="brand" href="/courses/1">Parkgolf Map</a>
        <nav class="site-nav">
          <a href="/courses/1">공개 상세</a>
          <a href="/admin/corrections">운영 요청</a>
        </nav>
      </div>
    </header>
    <main class="shell">
      {% block content %}{% endblock %}
    </main>
  </body>
</html>
```

```html
<!-- templates/admin_corrections.html -->
{% extends "base.html" %}

{% block content %}
  <section class="page-head">
    <p class="eyebrow">운영 화면</p>
    <h1>정정 요청 목록</h1>
    <p class="lead">점주와 사용자가 보낸 요청을 최신순으로 확인합니다.</p>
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
      <h2>표시할 정정 요청이 없습니다.</h2>
      <p>앱 시작 시 샘플 요청을 시드하거나 실제 요청을 적재해 주세요.</p>
    </section>
  {% endif %}
{% endblock %}
```

```css
/* static/site.css */
:root {
  --bg-top: #edf6e7;
  --bg-bottom: #f9fbf4;
  --panel: rgba(255, 255, 255, 0.88);
  --ink: #17351d;
  --muted: #5a6f5d;
  --line: #d6e3d0;
  --accent: #5f8d4e;
  --accent-soft: #e4efd8;
}

* {
  box-sizing: border-box;
}

body {
  margin: 0;
  color: var(--ink);
  font-family: "Segoe UI", "Noto Sans KR", sans-serif;
  background: linear-gradient(180deg, var(--bg-top) 0%, var(--bg-bottom) 100%);
}

a {
  color: inherit;
}

.shell {
  width: min(1080px, calc(100% - 32px));
  margin: 0 auto;
}

.site-header {
  padding: 24px 0 12px;
}

.header-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.brand,
.site-nav a {
  text-decoration: none;
}

.brand {
  font-weight: 800;
  letter-spacing: 0.02em;
}

.site-nav {
  display: flex;
  gap: 16px;
}

.site-nav a {
  padding: 10px 14px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.55);
  border: 1px solid var(--line);
}

.hero-card,
.info-card,
.empty-state,
.table-card,
.page-head {
  background: var(--panel);
  border: 1px solid var(--line);
  border-radius: 24px;
  box-shadow: 0 12px 40px rgba(30, 50, 20, 0.08);
}

.hero-card,
.empty-state,
.page-head {
  padding: 32px;
  margin: 18px 0 20px;
}

.table-card,
.info-card {
  padding: 24px;
}

.info-grid {
  display: grid;
  gap: 16px;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
}

.eyebrow {
  margin: 0 0 8px;
  color: var(--accent);
  font-size: 0.9rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.lead {
  color: var(--muted);
}

dl {
  margin: 0;
}

dl div {
  padding: 12px 0;
  border-bottom: 1px solid var(--line);
}

dl div:last-child {
  border-bottom: 0;
}

dt {
  font-size: 0.85rem;
  color: var(--muted);
  margin-bottom: 6px;
}

dd {
  margin: 0;
  font-weight: 600;
}

.data-table {
  width: 100%;
  border-collapse: collapse;
}

.data-table th,
.data-table td {
  padding: 14px 12px;
  text-align: left;
  border-bottom: 1px solid var(--line);
}

.badge {
  display: inline-flex;
  padding: 6px 10px;
  border-radius: 999px;
  font-size: 0.85rem;
  font-weight: 700;
  background: var(--accent-soft);
}

.badge[data-status="접수"] {
  background: #e7f0dc;
}

.badge[data-status="검토중"] {
  background: #fff1cf;
}

.badge[data-status="추가확인필요"] {
  background: #ffe0d8;
}

.badge[data-status="승인"] {
  background: #d8f0dc;
}

.badge[data-status="반려"] {
  background: #f4d9dd;
}
```

- [ ] **Step 4: Run the admin-list tests to verify they pass**

Run: `python -m pytest tests/test_admin_corrections.py -v`  
Expected: PASS with `2 passed`

- [ ] **Step 5: Commit the admin list page**

```bash
git add app.py db.py templates/base.html templates/admin_corrections.html static/site.css tests/test_admin_corrections.py
git commit -m "feat: add admin correction request list page"
```

### Task 4: Build the Admin Correction Request Detail Page

**Files:**
- Create: `templates/admin_correction_detail.html`
- Modify: `app.py`
- Modify: `db.py`
- Modify: `static/site.css`
- Modify: `tests/test_admin_corrections.py`

- [ ] **Step 1: Add failing detail-route tests**

```python
# tests/test_admin_corrections.py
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
```

- [ ] **Step 2: Run the admin-detail tests to verify they fail**

Run: `python -m pytest tests/test_admin_corrections.py -v`  
Expected: FAIL with `404 != 200` for `/admin/corrections/1`

- [ ] **Step 3: Implement the detail query, route, template, and comparison layout styles**

```python
# db.py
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
```

```python
# app.py
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from db import (
    DB_PATH,
    database_exists,
    fetch_correction_request,
    fetch_correction_requests,
    fetch_course,
)
from seed import initialize_database

templates = Jinja2Templates(directory="templates")


def create_app(db_path: str | Path | None = None) -> FastAPI:
    app = FastAPI(title="Parkgolf Pages")
    app.state.db_path = Path(db_path or DB_PATH)
    app.mount("/static", StaticFiles(directory="static"), name="static")

    if database_exists(app.state.db_path):
        initialize_database(app.state.db_path)

    @app.get("/courses/{course_id}", response_class=HTMLResponse)
    def course_detail(request: Request, course_id: int):
        if not database_exists(app.state.db_path):
            return templates.TemplateResponse(
                request=request,
                name="course_detail.html",
                context={
                    "page_title": "파크골프장 상세",
                    "course": None,
                    "db_missing": True,
                },
            )

        course = fetch_course(app.state.db_path, course_id)
        if course is None:
            raise HTTPException(status_code=404, detail="Course not found")

        return templates.TemplateResponse(
            request=request,
            name="course_detail.html",
            context={
                "page_title": f"{course['name']} | 파크골프장 상세",
                "course": dict(course),
                "db_missing": False,
            },
        )

    @app.get("/admin/corrections", response_class=HTMLResponse)
    def admin_corrections(request: Request):
        requests_data = []

        if database_exists(app.state.db_path):
            requests_data = [
                dict(row) for row in fetch_correction_requests(app.state.db_path)
            ]

        return templates.TemplateResponse(
            request=request,
            name="admin_corrections.html",
            context={
                "page_title": "정정 요청 목록",
                "requests": requests_data,
            },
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
            },
        )

    return app


app = create_app()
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
      <h2>근거와 메모</h2>
      <dl>
        <div><dt>요청 사유</dt><dd>{{ correction.reason or "정보 없음" }}</dd></div>
        <div>
          <dt>증빙 링크</dt>
          <dd>
            {% if correction.evidence_url %}
              <a href="{{ correction.evidence_url }}" target="_blank" rel="noreferrer">증빙 바로가기</a>
            {% else %}
              정보 없음
            {% endif %}
          </dd>
        </div>
        <div><dt>증빙 메모</dt><dd>{{ correction.evidence_note or "정보 없음" }}</dd></div>
        <div><dt>검토 메모</dt><dd>{{ correction.reviewer_note or "정보 없음" }}</dd></div>
      </dl>
    </article>
  </section>
{% endblock %}
```

```css
/* static/site.css */
:root {
  --bg-top: #edf6e7;
  --bg-bottom: #f9fbf4;
  --panel: rgba(255, 255, 255, 0.88);
  --ink: #17351d;
  --muted: #5a6f5d;
  --line: #d6e3d0;
  --accent: #5f8d4e;
  --accent-soft: #e4efd8;
}

* {
  box-sizing: border-box;
}

body {
  margin: 0;
  color: var(--ink);
  font-family: "Segoe UI", "Noto Sans KR", sans-serif;
  background: linear-gradient(180deg, var(--bg-top) 0%, var(--bg-bottom) 100%);
}

a {
  color: inherit;
}

.shell {
  width: min(1080px, calc(100% - 32px));
  margin: 0 auto;
}

.site-header {
  padding: 24px 0 12px;
}

.header-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.brand,
.site-nav a {
  text-decoration: none;
}

.brand {
  font-weight: 800;
  letter-spacing: 0.02em;
}

.site-nav {
  display: flex;
  gap: 16px;
}

.site-nav a {
  padding: 10px 14px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.55);
  border: 1px solid var(--line);
}

.hero-card,
.info-card,
.empty-state,
.table-card,
.page-head {
  background: var(--panel);
  border: 1px solid var(--line);
  border-radius: 24px;
  box-shadow: 0 12px 40px rgba(30, 50, 20, 0.08);
}

.hero-card,
.empty-state,
.page-head {
  padding: 32px;
  margin: 18px 0 20px;
}

.table-card,
.info-card {
  padding: 24px;
}

.info-grid,
.detail-grid,
.comparison-grid {
  display: grid;
  gap: 16px;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
}

.comparison-grid {
  margin: 16px 0;
}

.eyebrow {
  margin: 0 0 8px;
  color: var(--accent);
  font-size: 0.9rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.lead {
  color: var(--muted);
}

dl {
  margin: 0;
}

dl div {
  padding: 12px 0;
  border-bottom: 1px solid var(--line);
}

dl div:last-child {
  border-bottom: 0;
}

dt {
  font-size: 0.85rem;
  color: var(--muted);
  margin-bottom: 6px;
}

dd {
  margin: 0;
  font-weight: 600;
}

.value-block {
  margin: 0;
  padding: 18px;
  border-radius: 18px;
  background: #f4f8ec;
  min-height: 96px;
  font-weight: 700;
}

.data-table {
  width: 100%;
  border-collapse: collapse;
}

.data-table th,
.data-table td {
  padding: 14px 12px;
  text-align: left;
  border-bottom: 1px solid var(--line);
}

.badge {
  display: inline-flex;
  padding: 6px 10px;
  border-radius: 999px;
  font-size: 0.85rem;
  font-weight: 700;
  background: var(--accent-soft);
}

.badge[data-status="접수"] {
  background: #e7f0dc;
}

.badge[data-status="검토중"] {
  background: #fff1cf;
}

.badge[data-status="추가확인필요"] {
  background: #ffe0d8;
}

.badge[data-status="승인"] {
  background: #d8f0dc;
}

.badge[data-status="반려"] {
  background: #f4d9dd;
}
```

- [ ] **Step 4: Run the admin-detail tests to verify they pass**

Run: `python -m pytest tests/test_admin_corrections.py -v`  
Expected: PASS with `4 passed`

- [ ] **Step 5: Commit the admin detail page**

```bash
git add app.py db.py templates/admin_correction_detail.html static/site.css tests/test_admin_corrections.py
git commit -m "feat: add admin correction request detail page"
```

### Task 5: Document Startup Commands and Verify the Whole Slice

**Files:**
- Modify: `README_parkgolf.md`
- Verify: `requirements.txt`
- Verify: `tests/test_seed.py`
- Verify: `tests/test_course_detail.py`
- Verify: `tests/test_admin_corrections.py`

- [ ] **Step 1: Update the README with web app setup and URLs**

````markdown
## 웹 페이지 실행

### 1. 의존성 설치
```bash
python -m pip install -r requirements.txt
```

### 2. SQLite 생성
```bash
python -c "from parkgolf_collector import load_csv_to_db; load_csv_to_db()"
```

### 3. FastAPI 서버 실행
```bash
python -m uvicorn app:app --reload
```

### 4. 확인 URL
- 공개 상세: `http://127.0.0.1:8000/courses/1`
- 운영 요청 목록: `http://127.0.0.1:8000/admin/corrections`
- 운영 요청 상세: `http://127.0.0.1:8000/admin/corrections/1`
````

- [ ] **Step 2: Run the full test suite**

Run: `python -m pytest -v`  
Expected: PASS with `9 passed`

- [ ] **Step 3: Smoke-test the app locally**

Run: `python -m uvicorn app:app --reload`  
Expected: console shows `Uvicorn running on http://127.0.0.1:8000`

Manual check:
- Open `http://127.0.0.1:8000/courses/1`
- Open `http://127.0.0.1:8000/admin/corrections`
- Open `http://127.0.0.1:8000/admin/corrections/1`

- [ ] **Step 4: Commit the docs and final verification pass**

```bash
git add README_parkgolf.md
git commit -m "docs: add parkgolf web app run instructions"
```
