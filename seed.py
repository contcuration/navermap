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
