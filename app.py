from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from db import (
    ALLOWED_CORRECTION_STATUSES,
    ALLOWED_COURSE_SORTS,
    DB_PATH,
    database_exists,
    fetch_correction_filter_options,
    fetch_correction_request,
    fetch_correction_request_logs,
    fetch_correction_requests,
    fetch_course,
    fetch_courses,
    fetch_featured_courses,
    fetch_regions,
    update_correction_request_status,
)
from seed import initialize_database


templates = Jinja2Templates(directory="templates")


def create_app(db_path: str | Path | None = None) -> FastAPI:
    app = FastAPI(title="Parkgolf Pages")
    app.state.db_path = Path(db_path or DB_PATH)
    app.mount("/static", StaticFiles(directory="static"), name="static")

    if database_exists(app.state.db_path):
        initialize_database(app.state.db_path)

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
                    "featured_courses": [],
                    "quick_links": [
                        {
                            "label": "서울 인기",
                            "href": "/courses?region=서울",
                            "description": "서울 지역 코스 보기",
                        },
                        {
                            "label": "경기 추천",
                            "href": "/courses?region=경기",
                            "description": "경기 지역 코스 보기",
                        },
                        {
                            "label": "홀 수 많은 코스",
                            "href": "/courses?sort=holes_desc",
                            "description": "홀 수 기준 정렬",
                        },
                    ],
                    "regions": [],
                    "filters": {"region": region, "q": q, "sort": normalized_sort},
                    "result_count": 0,
                    "db_missing": True,
                },
            )

        quick_links = [
            {
                "label": "서울 인기",
                "href": "/courses?region=서울",
                "description": "서울 지역 코스 보기",
            },
            {
                "label": "경기 추천",
                "href": "/courses?region=경기",
                "description": "경기 지역 코스 보기",
            },
            {
                "label": "홀 수 많은 코스",
                "href": "/courses?sort=holes_desc",
                "description": "홀 수 기준 정렬",
            },
        ]
        courses = [
            dict(row)
            for row in fetch_courses(
                app.state.db_path,
                region=region,
                query=q,
                sort=normalized_sort,
            )
        ]
        featured_courses = [
            dict(row) for row in fetch_featured_courses(app.state.db_path)
        ]

        return templates.TemplateResponse(
            request=request,
            name="course_list.html",
            context={
                "page_title": "파크골프장 찾기",
                "courses": courses,
                "featured_courses": featured_courses,
                "quick_links": quick_links,
                "regions": fetch_regions(app.state.db_path),
                "filters": {"region": region, "q": q, "sort": normalized_sort},
                "result_count": len(courses),
                "db_missing": False,
            },
        )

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
                    dict(row)
                    for row in fetch_correction_request_logs(app.state.db_path, request_id)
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

    return app


app = create_app()
