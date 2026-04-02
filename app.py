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
