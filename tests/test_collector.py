import io
import sys
import sqlite3

import parkgolf_collector as collector


def test_load_csv_to_db_supports_cp949_stdout(tmp_path, monkeypatch):
    csv_path = tmp_path / "parkgolf_courses.csv"
    db_path = tmp_path / "parkgolf.db"
    csv_path.write_text(
        (
            "name,region,city,address,phone,hours,price,homepage,holes,map_url,source_url\n"
            "테스트 파크골프장,서울,강남구,,,,,,18,,https://example.com/source\n"
        ),
        encoding="utf-8-sig",
    )

    monkeypatch.setattr(collector, "CSV_PATH", str(csv_path))
    monkeypatch.setattr(collector, "DB_PATH", str(db_path))

    stdout_buffer = io.BytesIO()
    fake_stdout = io.TextIOWrapper(stdout_buffer, encoding="cp949")
    monkeypatch.setattr(sys, "stdout", fake_stdout)

    collector.load_csv_to_db()

    fake_stdout.flush()
    output = stdout_buffer.getvalue().decode("cp949")

    assert "적재 완료" in output


def test_load_csv_to_db_resets_course_ids_on_repeat_load(tmp_path, monkeypatch):
    csv_path = tmp_path / "parkgolf_courses.csv"
    db_path = tmp_path / "parkgolf.db"
    csv_path.write_text(
        (
            "name,region,city,address,phone,hours,price,homepage,holes,map_url,source_url\n"
            "테스트 파크골프장,서울,강남구,,,,,,18,,https://example.com/source\n"
        ),
        encoding="utf-8-sig",
    )

    monkeypatch.setattr(collector, "CSV_PATH", str(csv_path))
    monkeypatch.setattr(collector, "DB_PATH", str(db_path))

    collector.load_csv_to_db()
    collector.load_csv_to_db()

    connection = sqlite3.connect(db_path)
    ids = [row[0] for row in connection.execute("SELECT id FROM courses ORDER BY id").fetchall()]
    connection.close()

    assert ids == [1]
