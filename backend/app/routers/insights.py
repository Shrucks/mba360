from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import rules
from ..config import DEMO_LOGIN
from ..db import get_db
from ..models import Activity, Checkin, PlanItem, Share, User
from ..pdf import render_pdf
from ..security import student_user
from ..services import (build_report, career_status, current_month, month_activities, month_param, plan_rows,
                        readiness_for, roadmap_for, shift_month, wellbeing_stats)

router = APIRouter(tags=["Output: dashboards & reports"])


@router.get("/meta", summary="Reference data: interests, skills, rules")
def meta():
    return {"interests": rules.INTERESTS, "focus_areas": rules.FOCUS_AREAS, "types": rules.ACTIVITY_TYPES,
            "skills": rules.all_skill_names(), "rules": rules.RULES, "universal": rules.UNIVERSAL,
            "weights": rules.TYPE_WEIGHT, "current_month": current_month(), "demo_login": DEMO_LOGIN}


@router.get("/dashboard", summary="Overview: metrics, statuses, progress, next best actions")
def dashboard(month: str = Depends(month_param), user: User = Depends(student_user), db: Session = Depends(get_db)):
    rep = build_report(db, user, month)
    rep["next_actions"] = [p for p in rep["plan"] if not p["done"]][:3]
    return rep


@router.get("/report", summary="Monthly development report (JSON)")
def report(month: str = Depends(month_param), user: User = Depends(student_user), db: Session = Depends(get_db)):
    return build_report(db, user, month)


@router.get("/report.pdf", summary="Monthly development report (PDF download)", response_class=StreamingResponse)
def report_pdf(month: str = Depends(month_param), user: User = Depends(student_user), db: Session = Depends(get_db)):
    buf = render_pdf(build_report(db, user, month))
    return StreamingResponse(buf, media_type="application/pdf",
                             headers={"Content-Disposition": f'attachment; filename="MBA360_report_{month}.pdf"'})


@router.get("/roadmap", summary="Career roadmap: skill levels and gaps")
def roadmap(month: str = Depends(month_param), user: User = Depends(student_user), db: Session = Depends(get_db)):
    if not user.interest:
        raise HTTPException(400, "Choose a career interest in your profile first")
    road = roadmap_for(db, user, month)
    status, detail, pct = career_status(road)
    return {"interest": user.interest, "readiness": pct, "status": status, "detail": detail, "skills": road}


@router.get("/trend", summary="Month-over-month growth (last 4 months)")
def trend(month: str = Depends(month_param), user: User = Depends(student_user), db: Session = Depends(get_db)):
    out = []
    for i in range(3, -1, -1):
        m = shift_month(month, -i)
        acts = month_activities(db, user.id, m)
        st = wellbeing_stats(db, user.id, m)
        plan = plan_rows(db, user.id, m)
        out.append({"month": m, "activities": len(acts), "hours": round(sum(a.hours or 0 for a in acts), 1),
                    "readiness": readiness_for(db, user, m), "avg_sleep": st["avg_sleep"], "avg_stress": st["avg_stress"],
                    "plan_total": len(plan), "plan_done": sum(p.done for p in plan)})
    while len(out) > 1 and out[0]["activities"] == 0 and out[0]["avg_sleep"] is None:
        out.pop(0)
    return out


@router.get("/mis", summary="Live numbers for each stage of the MIS cycle")
def mis_cycle(month: str = Depends(month_param), user: User = Depends(student_user), db: Session = Depends(get_db)):
    rep = build_report(db, user, month)
    count = lambda model, col: db.scalar(select(func.count()).select_from(model).where(col == user.id))
    last_a = db.scalar(select(func.max(Activity.date)).where(Activity.user_id == user.id))
    last_c = db.scalar(select(func.max(Checkin.date)).where(Checkin.user_id == user.id))
    last = max([d for d in (last_a, last_c) if d], default=None)
    prev = plan_rows(db, user.id, shift_month(month, -1))
    n_act, n_ci = count(Activity, Activity.user_id), count(Checkin, Checkin.user_id)
    return {
        "month": month,
        "input": {"activities": n_act, "checkins": n_ci, "last_entry": last.isoformat() if last else None},
        "processing": {"interest": user.interest, "rules": len(rules.required_skills(user.interest)),
                       "weights": rules.TYPE_WEIGHT, "covered_score": rules.COVERED_SCORE},
        "database": {"engine": "PostgreSQL " + (db.scalar(select(func.current_setting("server_version"))) or ""),
                     "tables": {"activities": n_act, "checkins": n_ci,
                                "plan_items": count(PlanItem, PlanItem.user_id), "shares": count(Share, Share.student_id)}},
        "output": {"status": rep["status"], "readiness": rep["career_readiness"], "gaps": len(rep["gaps"])},
        "decision": {"plan_total": len(rep["plan"]), "plan_done": sum(p["done"] for p in rep["plan"]),
                     "prev_total": len(prev), "prev_done": sum(p.done for p in prev),
                     "readiness_change": rep["readiness_change"]},
    }
