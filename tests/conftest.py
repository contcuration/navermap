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
            ('월드컵공원 파크골프장', '서울', '마포구', '서울 마포구 상암동', '', '', '', 18, 'https://parkgolflist.com/seoul/'),
            ('하남 미사 파크골프장', '경기', '하남시', '경기 하남시 미사동', '', '', '', 36, 'https://parkgolflist.com/gyeonggi/'),
            ('양평 쉬자파크 파크골프장', '경기', '양평군', '경기 양평군 양평읍', '', '', '', 9, 'https://parkgolflist.com/gyeonggi/'),
            ('해운대 파크골프장', '부산', '해운대구', '부산 해운대구 우동', '', '', '', 18, 'https://parkgolflist.com/busan/'),
            ('삼락 파크골프장', '부산', '사상구', '부산 사상구 삼락동', '', '', '', 27, 'https://parkgolflist.com/busan/');
        """
    )
    connection.commit()
    connection.close()
    return db_path
