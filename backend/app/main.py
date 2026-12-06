"""MBA360 API - FastAPI + PostgreSQL.

MIS cycle: INPUT (activities, check-ins) -> PROCESSING (rules, services) -> DATABASE (PostgreSQL)
-> OUTPUT (dashboard, report, PDF) -> DECISION & FEEDBACK (monthly plan).
Interactive API docs: /docs
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from .config import CORS_ORIGINS, FRONTEND_DIST
from .db import engine
from .excel import focus_for, sync_in_background
from .routers import activities, auth, excel, insights, join, plan, sharing

@asynccontextmanager
async def lifespan(_app):
    sync_in_background()  # make sure the live Excel workbook exists and is current
    yield


app = FastAPI(title="MBA360° API", lifespan=lifespan, version="1.0.0",
              description="Integrated student development platform: Learn · Career · Well-being. "
                          "Click **Authorize** and paste a token from `/api/auth/login` to try protected endpoints.")

app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS, allow_methods=["*"], allow_headers=["*"])


@app.middleware("http")
async def excel_sync(request: Request, call_next):
    """After every successful change to the data, refresh the live Excel workbook."""
    response = await call_next(request)
    if (request.method in ("POST", "PUT", "DELETE") and request.url.path.startswith("/api/")
            and not request.url.path.startswith("/api/auth/login") and response.status_code < 400):
        sync_in_background(focus_for(request.method, request.url.path))
    return response





@app.exception_handler(HTTPException)
async def http_error(_req: Request, exc: HTTPException):
    return JSONResponse({"error": exc.detail}, status_code=exc.status_code)


@app.exception_handler(RequestValidationError)
async def validation_error(_req: Request, exc: RequestValidationError):
    first = exc.errors()[0]
    field = ".".join(str(p) for p in first.get("loc", [])[1:]) or "request"
    msg = first.get("msg", "Invalid input").removeprefix("Value error, ")
    details = [{"field": ".".join(str(p) for p in e.get("loc", [])[1:]), "message": str(e.get("msg", ""))} for e in exc.errors()]
    return JSONResponse({"error": f"{field}: {msg}", "details": details}, status_code=422)


for r in (auth.router, activities.router, insights.router, plan.router, sharing.router, excel.router, join.router):
    app.include_router(r, prefix="/api")


@app.get("/api/health", tags=["System"], summary="API and database health check")
def health():
    with engine.connect() as c:
        version = c.execute(text("SHOW server_version")).scalar()
    return {"status": "ok", "database": f"PostgreSQL {version}"}


# Serve the built React app (frontend/dist) when present - one port for demos.
if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path.startswith("api/"):
            raise HTTPException(404, "Not found")
        f = FRONTEND_DIST / path
        return FileResponse(f if path and f.is_file() else FRONTEND_DIST / "index.html")
