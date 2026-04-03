"""
파크골프장 데이터 수집기 v2
실행 순서: 크롤링 → CSV 생성 → (검토 후) SQLite 적재

사용법:
    pip install requests beautifulsoup4 pandas

    # 1. 네이버 API 키 아래에 입력
    # 2. python parkgolf_collector.py
    # 3. parkgolf_courses.csv 열어서 price 컬럼 보완
    # 4. 스크립트 하단 load_csv_to_db() 주석 해제 후 재실행
"""

import os
import re
import time
import json
import sqlite3
import requests
from bs4 import BeautifulSoup
import pandas as pd

# ─────────────────────────────────────
# 설정
# ─────────────────────────────────────
NAVER_CLIENT_ID     = os.getenv("NAVER_CLIENT_ID", "b395lp0gky")
NAVER_CLIENT_SECRET = os.getenv("NAVER_CLIENT_SECRET", "dZXX1yY0X7dORxmZr27pIPU3ja5GT8GQEW5oJDgO")

CSV_PATH = "parkgolf_courses.csv"
DB_PATH  = "parkgolf.db"

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

# 지역 슬러그 → 한글명 매핑
REGIONS = {
    "seoul":     "서울",
    "gyeonggi":  "경기",
    "incheon":   "인천",
    "busan":     "부산",
    "ulsan":     "울산",
    "gyeongnam": "경남",
    "gyeongbuk": "경북",
    "daegu":     "대구",
    "gangwon":   "강원",
    "daejeon":   "대전",
    "chungnam":  "충남",
    "chungbuk":  "충북",
    "gwangju":   "광주",
    "jeonnam":   "전남",
    "jeonbuk":   "전북",
    "jeju":      "제주",
}


# ─────────────────────────────────────
# STEP 1: parkgolflist.com 크롤링
# ─────────────────────────────────────
def crawl_region(slug: str, region_name: str) -> list:
    """지역 페이지 테이블에서 파크골프장 목록을 파싱합니다."""
    url = f"https://parkgolflist.com/{slug}/"
    try:
        resp = requests.get(url, headers=HEADERS, timeout=10)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
    except Exception as e:
        print(f"  [경고] {region_name} 접속 실패: {e}")
        return []

    courses = []

    for table in soup.select("table"):
        for row in table.select("tr"):
            cells = row.find_all(["td", "th"])
            if len(cells) < 3:
                continue

            name_text = cells[0].get_text(strip=True)
            city_text = cells[1].get_text(strip=True)
            hole_text = cells[2].get_text(strip=True)

            # 헤더 행 건너뜀
            if name_text in ["구장명", "골프장명", "이름", "No", "홀 수", "홀수"]:
                continue
            if not name_text:
                continue

            hole_match = re.search(r"(\d+)", hole_text)
            holes = hole_match.group(1) if hole_match else ""

            courses.append({
                "name":       name_text,
                "region":     region_name,
                "city":       city_text,
                "holes":      holes,
                "address":    "",
                "phone":      "",
                "hours":      "",
                "price":      "",
                "homepage":   "",
                "map_url":    "",
                "source_url": url,
            })

    return courses


def crawl_parkgolflist() -> list:
    """전체 지역을 순회하며 파크골프장 목록을 수집합니다."""
    print("\n[1/3] parkgolflist.com 크롤링 시작...")
    all_courses = []

    for slug, region_name in REGIONS.items():
        print(f"  → {region_name} 수집 중...", end=" ", flush=True)
        courses = crawl_region(slug, region_name)
        print(f"{len(courses)}개")
        all_courses.extend(courses)
        time.sleep(1.0)

    print(f"  [완료] 전체 {len(all_courses)}개 수집 완료")
    return all_courses


# ─────────────────────────────────────
# STEP 2: 네이버 Local Search API
# ─────────────────────────────────────
def search_naver(name: str) -> dict:
    url = "https://openapi.naver.com/v1/search/local.json"
    params = {"query": name, "display": 1, "sort": "comment"}
    headers = {
        "X-Naver-Client-Id":     NAVER_CLIENT_ID,
        "X-Naver-Client-Secret": NAVER_CLIENT_SECRET,
    }
    try:
        resp = requests.get(url, params=params, headers=headers, timeout=8)
        resp.raise_for_status()
        items = resp.json().get("items", [])
        if not items:
            return {}
        item = items[0]
        return {
            "address": item.get("roadAddress") or item.get("address", ""),
            "phone":   item.get("telephone", ""),
            "map_url": item.get("link", ""),
        }
    except Exception as e:
        print(f"    [경고] 네이버 검색 실패 ({name}): {e}")
        return {}


def crawl_naver_place(map_url: str) -> dict:
    if not map_url:
        return {}
    try:
        time.sleep(1.5)
        resp = requests.get(map_url, headers=HEADERS, timeout=10)
        soup = BeautifulSoup(resp.text, "html.parser")
        result = {}

        for a in soup.find_all("a", href=True):
            href = a["href"]
            if href.startswith("http") and "naver" not in href and "kakao" not in href:
                result["homepage"] = href
                break

        ld = soup.find("script", type="application/ld+json")
        if ld:
            try:
                data = json.loads(ld.string)
                oh = data.get("openingHours") or data.get("openingHoursSpecification")
                if oh:
                    result["hours"] = json.dumps(oh, ensure_ascii=False)
            except Exception:
                pass

        return result
    except Exception as e:
        print(f"    [경고] 플레이스 크롤링 실패: {e}")
        return {}


def enrich_with_naver(courses: list) -> list:
    print("\n[2/3] 네이버 API 정보 보완 중...")

    if NAVER_CLIENT_ID == "여기에_클라이언트_ID_입력":
        print("  [경고] 네이버 API 키 미설정 - 건너뜀")
        print("      NAVER_CLIENT_ID / NAVER_CLIENT_SECRET 입력 후 재실행하세요.")
        return courses

    for i, course in enumerate(courses):
        print(f"  [{i+1}/{len(courses)}] {course['name']}")
        naver = search_naver(course["name"])
        place = crawl_naver_place(naver.get("map_url", ""))

        course["address"]  = course["address"]  or naver.get("address", "")
        course["phone"]    = course["phone"]    or naver.get("phone", "")
        course["map_url"]  = course["map_url"]  or naver.get("map_url", "")
        course["homepage"] = course["homepage"] or place.get("homepage", "")
        course["hours"]    = course["hours"]    or place.get("hours", "")
        time.sleep(1.0)

    print("  [완료] 네이버 보완 완료")
    return courses


# ─────────────────────────────────────
# STEP 3: CSV 저장
# ─────────────────────────────────────
COLUMNS = ["name", "region", "city", "address", "phone",
           "hours", "price", "homepage", "holes", "map_url", "source_url"]

def save_csv(courses: list):
    print(f"\n[3/3] CSV 저장 중...")
    rows = [{col: c.get(col, "") for col in COLUMNS} for c in courses]
    df = pd.DataFrame(rows, columns=COLUMNS)
    df.to_csv(CSV_PATH, index=False, encoding="utf-8-sig")
    print(f"  [완료] {len(df)}개 저장 완료 - {CSV_PATH}")
    print()
    print("  다음 단계")
    print(f"  1. '{CSV_PATH}' 파일을 엑셀로 열기")
    print("  2. price 컬럼에 이용요금 직접 입력")
    print("  3. 빈 칸 확인 및 보완 후 저장")
    print("  4. 이 스크립트 하단 load_csv_to_db() 주석 해제 후 재실행")


# ─────────────────────────────────────
# STEP 4: CSV → SQLite (검토 완료 후 실행)
# ─────────────────────────────────────
def load_csv_to_db():
    print(f"\n[DB 적재] {CSV_PATH} → {DB_PATH}")

    if not os.path.exists(CSV_PATH):
        print(f"  [오류] CSV 파일 없음: {CSV_PATH}")
        return

    df = pd.read_csv(CSV_PATH, encoding="utf-8-sig")
    conn = sqlite3.connect(DB_PATH)
    cur  = conn.cursor()

    cur.executescript("""
        CREATE TABLE IF NOT EXISTS courses (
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
        CREATE TABLE IF NOT EXISTS sync_log (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            action    TEXT,
            row_count INTEGER,
            ran_at    TEXT DEFAULT (datetime('now','localtime'))
        );
    """)

    cur.execute("DELETE FROM courses")
    cur.execute("DELETE FROM sqlite_sequence WHERE name = 'courses'")

    inserted = 0
    for _, row in df.iterrows():
        try:
            holes = int(float(str(row.get("holes", "")))) if str(row.get("holes", "")).strip() else None
        except ValueError:
            holes = None

        cur.execute("""
            INSERT INTO courses
                (name, region, city, address, phone, hours, price, homepage, holes, map_url, source_url)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            str(row.get("name", "")).strip(),
            str(row.get("region", "")).strip(),
            str(row.get("city", "")).strip(),
            str(row.get("address", "")).strip(),
            str(row.get("phone", "")).strip(),
            str(row.get("hours", "")).strip(),
            str(row.get("price", "")).strip(),
            str(row.get("homepage", "")).strip(),
            holes,
            str(row.get("map_url", "")).strip(),
            str(row.get("source_url", "")).strip(),
        ))
        inserted += 1

    cur.execute("INSERT INTO sync_log (action, row_count) VALUES (?, ?)", ("initial_load", inserted))
    conn.commit()
    conn.close()
    print(f"  [완료] {inserted}개 적재 완료 - {DB_PATH}")


# ─────────────────────────────────────
# 실행
# ─────────────────────────────────────
if __name__ == "__main__":
    courses = crawl_parkgolflist()

    if not courses:
        print("[오류] 수집된 데이터가 없습니다.")
        exit(1)

    courses = enrich_with_naver(courses)
    save_csv(courses)

    # ── CSV 검토 완료 후 아래 주석 해제 ──
    # load_csv_to_db()
