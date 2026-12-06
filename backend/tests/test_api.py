"""End-to-end API tests against the local PostgreSQL database (reseeds demo data).

Run from backend/:  ../.venv/bin/pytest -q
"""
import datetime as dt
import os

os.environ["EXCEL_LIVE"] = "0"  # tests must never type into a workbook someone has open in Excel

import pytest
from fastapi.testclient import TestClient

import seed
from app.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def fresh_data():
    seed.main()
    yield
    seed.main()


def login(email, pw):
    r = client.post("/api/auth/login", json={"email": email, "password": pw})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["token"]}


def student():
    return login("demo@mba360.test", "demo1234")


def mentor():
    return login("mentor@mba360.test", "mentor1234")


def test_health_reports_postgres():
    assert client.get("/api/health").json()["database"].startswith("PostgreSQL")


def test_dashboard_matches_finance_example():
    d = client.get("/api/dashboard", headers=student()).json()
    assert d["career_readiness"] == 57 and d["readiness_change"] == 14
    assert [g["skill"] for g in d["gaps"]] == ["Financial Modelling", "Valuation", "Excel & Power BI"]
    assert d["next_actions"][0]["title"] == "Complete a financial modelling module"


def test_feedback_loop_logging_activity_updates_plan():
    h = student()
    r = client.post("/api/activities", headers=h, json={"title": "Modelling module", "type": "course", "skill": "Financial Modelling",
                                                       "status": "completed", "hours": 10, "date": dt.date.today().isoformat()})
    assert r.status_code == 201
    plan = client.post("/api/plan/regenerate", headers=h, json={}).json()
    assert "Complete a financial modelling module" not in [p["title"] for p in plan]
    assert client.get("/api/roadmap", headers=h).json()["readiness"] == 71


def test_validation_errors_are_readable():
    h = student()
    assert client.post("/api/activities", headers=h, json={"title": "x", "type": "nope", "date": "2026-01-01"}).status_code == 422
    r = client.post("/api/checkins", headers=h, json={"date": "2026-01-01", "stress": 9})
    assert r.status_code == 422 and r.json()["error"].startswith("stress")


def test_pdf_report_downloads():
    r = client.get("/api/report.pdf", headers=student())
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf" and r.content[:4] == b"%PDF"


def test_mentor_sees_summary_but_not_wellbeing():
    rep = client.get("/api/mentor/students/1/report", headers=mentor()).json()
    assert "wellbeing" not in rep and all(p["category"] != "wellbeing" for p in rep["plan"])
    assert rep["status"][2]["detail"] == "Details stay private to the student."


def test_roles_and_auth_are_enforced():
    assert client.get("/api/dashboard").status_code == 401
    assert client.get("/api/dashboard", headers=mentor()).status_code == 403
    assert client.get("/api/mentor/students", headers=student()).status_code == 403


def test_revoking_share_blocks_mentor():
    client.delete("/api/shares/2", headers=student())
    assert client.get("/api/mentor/students/1/report", headers=mentor()).status_code == 403


def test_register_and_duplicate_email():
    r = client.post("/api/auth/register", json={"name": "New", "email": "new@example.org", "password": "secret1", "interest": "Analytics"})
    assert r.status_code == 201
    assert client.post("/api/auth/register", json={"name": "N", "email": "new@example.org", "password": "secret1"}).status_code == 409


def test_excel_live_sync_and_download():
    from openpyxl import load_workbook
    from app.excel import MASTER, sync_master
    h = student()
    client.post("/api/activities", headers=h, json={"title": "Excel check", "type": "event", "status": "completed",
                                                   "date": dt.date.today().isoformat()})
    sync_master()  # the API also does this in the background after every change
    wb = load_workbook(MASTER)
    assert {"Dashboard", "Activities", "Well-being", "Action Plans", "Users"} <= set(wb.sheetnames)
    assert any(row[3] == "Excel check" for row in wb["Activities"].iter_rows(values_only=True))
    r = client.get("/api/excel/my-data.xlsx", headers=h)
    assert r.status_code == 200 and r.content[:2] == b"PK"
