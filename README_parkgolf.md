# 파크골프장 데이터 수집기

## 실행 순서

### 1. 라이브러리 설치
```bash
pip install requests beautifulsoup4 pandas
```

### 2. 네이버 API 키 설정
`parkgolf_collector.py` 파일 상단에서 수정:
```python
NAVER_CLIENT_ID     = "발급받은_클라이언트_ID"
NAVER_CLIENT_SECRET = "발급받은_시크릿"
```

### 3. 크롤링 실행
```bash
python parkgolf_collector.py
```
→ `parkgolf_courses.csv` 파일이 생성됩니다.

### 4. CSV 검토 및 보완 (중요!)
엑셀 또는 구글 시트로 `parkgolf_courses.csv` 를 열어서:
- `price` 컬럼 (이용요금) 직접 입력
- 빈 칸 확인 및 보완
- 저장 (UTF-8 형식 유지)

### 5. DB 적재
Python에서 실행:
```python
from parkgolf_collector import load_csv_to_db
load_csv_to_db()
```
또는 `parkgolf_collector.py` 하단 주석 해제 후 재실행.

→ `parkgolf.db` SQLite 파일이 생성됩니다.

---

## CSV 컬럼 설명

| 컬럼 | 설명 | 출처 |
|------|------|------|
| name | 파크골프장명 | parkgolflist.com |
| region | 지역 | parkgolflist.com |
| address | 주소 | 네이버 API |
| phone | 전화번호 | 네이버 API |
| hours | 영업시간 | 네이버 플레이스 |
| price | 이용요금 | **수동 입력** |
| homepage | 홈페이지 | 네이버 플레이스 |
| holes | 홀 수 | parkgolflist.com |
| map_url | 네이버 지도 링크 | 네이버 API |
| source_url | 원본 페이지 | parkgolflist.com |

---

## DB 스키마

```sql
-- 파크골프장 기본 정보
CREATE TABLE courses (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL,
    region     TEXT,
    address    TEXT,
    phone      TEXT,
    hours      TEXT,     -- 영업시간 (텍스트 또는 JSON)
    price      TEXT,     -- 이용요금
    homepage   TEXT,
    holes      INTEGER,  -- 홀 수
    map_url    TEXT,     -- 네이버 지도 링크
    source_url TEXT,     -- parkgolflist.com 원본 URL
    created_at TEXT DEFAULT (datetime('now','localtime'))
);

-- 수집 이력
CREATE TABLE sync_log (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    action    TEXT,
    row_count INTEGER,
    ran_at    TEXT DEFAULT (datetime('now','localtime'))
);
```

---

## 다음 단계

DB가 만들어지면 **FastAPI 서버**를 연결해서 웹앱/모바일 앱에서 사용하면 됩니다.

주요 API 엔드포인트 예시:
- `GET /courses` — 전체 목록
- `GET /courses?region=경기` — 지역 필터
- `GET /courses/{id}` — 상세 정보

---

## 웹 페이지 실행

### 1. 의존성 설치
```bash
C:\Users\L\.config\superpowers\worktrees\navermap\codex\parkgolf-pages\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 2. SQLite 생성
```bash
C:\Users\L\.config\superpowers\worktrees\navermap\codex\parkgolf-pages\.venv\Scripts\python.exe -c "from parkgolf_collector import load_csv_to_db; load_csv_to_db()"
```

### 3. FastAPI 서버 실행
```bash
C:\Users\L\.config\superpowers\worktrees\navermap\codex\parkgolf-pages\.venv\Scripts\python.exe -m uvicorn app:app --reload
```

### 4. 확인 URL
- 공개 목록: `http://127.0.0.1:8000/courses`
- 공개 상세: `http://127.0.0.1:8000/courses/1`
- 운영 요청 목록: `http://127.0.0.1:8000/admin/corrections`
- 운영 요청 상세: `http://127.0.0.1:8000/admin/corrections/1`

### 5. 목록/검색 사용법
- `/courses`는 추천 구장, 빠른 탐색, 검색 결과가 함께 보이는 공개 진입 화면입니다.
- 상단 추천 칩으로 `서울`, `경기`, `홀 수 많은 코스`를 바로 탐색할 수 있습니다.
- `region`으로 지역을 선택할 수 있습니다.
- `q`로 파크골프장 이름을 검색할 수 있습니다.
- `sort=name_asc|region_asc|holes_desc`로 정렬할 수 있습니다.

예시:
- `http://127.0.0.1:8000/courses?region=서울`
- `http://127.0.0.1:8000/courses?region=경기`
- `http://127.0.0.1:8000/courses?q=탄천`
- `http://127.0.0.1:8000/courses?region=부산&q=해운대&sort=holes_desc`

### 6. 운영자 상태 관리
- 운영 요청 목록 페이지에서 `상태`, `요청 유형`, `수정 필드`로 필터링할 수 있습니다.
- 운영 요청 상세 페이지에서 상태를 변경할 수 있습니다.
- 처리 메모를 저장할 수 있습니다.
- 상태 변경 이력은 상세 페이지 하단에서 확인할 수 있습니다.
- 이번 단계에서는 승인된 내용을 `courses` 테이블에 자동 반영하지 않습니다.
