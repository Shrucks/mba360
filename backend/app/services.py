"""MIS processing layer: turns raw entries into statuses, insights and a monthly plan."""
import datetime as dt

from fastapi import HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import rules
from .models import Activity, Checkin, PlanItem, Share, User
from .schemas import ActivityOut, PlanItemOut

DISCLAIMER = ("Recommendations are rule-based guidance, not guarantees. "
              "Well-being tracking is for self-reflection and is not a medical diagnosis.")


# ---------------------------------------------------------------- months
def current_month() -> str:
    return dt.date.today().strftime("%Y-%m")


def month_param(month: str | None = Query(None, pattern=r"^\d{4}-\d{2}$", description="YYYY-MM, defaults to this month")) -> str:
    return month or current_month()


def shift_month(month: str, delta: int) -> str:
    y, m = map(int, month.split("-"))
    idx = y * 12 + (m - 1) + delta
    return f"{idx // 12:04d}-{idx % 12 + 1:02d}"


def month_range(month: str) -> tuple[dt.date, dt.date]:
    y, m = map(int, month.split("-"))
    if not 1 <= m <= 12:
        raise HTTPException(422, "Invalid month")
    first = dt.date(y, m, 1)
    return first, dt.date(y + (m == 12), m % 12 + 1, 1)


# ---------------------------------------------------------------- queries
def month_activities(db: Session, uid: int, month: str) -> list[Activity]:
    first, nxt = month_range(month)
    return list(db.scalars(select(Activity).where(Activity.user_id == uid, Activity.date >= first, Activity.date < nxt)
                           .order_by(Activity.date.desc(), Activity.id.desc())))


def activities_until(db: Session, uid: int, month: str) -> list[Activity]:
    """Skill evidence is cumulative: everything up to the end of `month`."""
    _, nxt = month_range(month)
    return list(db.scalars(select(Activity).where(Activity.user_id == uid, Activity.date < nxt)))


def month_checkins(db: Session, uid: int, month: str) -> list[Checkin]:
    first, nxt = month_range(month)
    return list(db.scalars(select(Checkin).where(Checkin.user_id == uid, Checkin.date >= first, Checkin.date < nxt)
                           .order_by(Checkin.date, Checkin.id)))


def plan_rows(db: Session, uid: int, month: str) -> list[PlanItem]:
    return list(db.scalars(select(PlanItem).where(PlanItem.user_id == uid, PlanItem.month == month)
                           .order_by(PlanItem.done, PlanItem.position, PlanItem.id)))


# ---------------------------------------------------------------- calculations
def wellbeing_stats(db: Session, uid: int, month: str) -> dict:
    cs = month_checkins(db, uid, month)

    def avg(key):
        vals = [getattr(c, key) for c in cs if getattr(c, key) is not None]
        return round(sum(vals) / len(vals), 2) if vals else None

    first, nxt = month_range(month)
    today = dt.date.today()
    last = min(today, nxt - dt.timedelta(days=1))
    days = (last - first).days + 1 if first <= today else (nxt - first).days
    weeks = max(days, 7) / 7
    exercise = sum(c.exercise_minutes or 0 for c in cs)
    return {"count": len(cs), "avg_sleep": avg("sleep_hours"), "avg_stress": avg("stress"), "avg_mood": avg("mood"),
            "exercise_per_week": round(exercise / weeks, 1), "checkins": cs}


def learning_status(acts: list[Activity], month: str):
    """Share of the month's elapsed weeks (max 4) with at least one activity."""
    weeks = {min((a.date.day - 1) // 7, 3) for a in acts}
    today = dt.date.today()
    elapsed = min((today.day - 1) // 7, 3) + 1 if month == current_month() else 4
    ratio = len(weeks) / elapsed
    status = "Good" if ratio >= 0.75 else "In progress" if ratio >= 0.5 else "Needs attention"
    return status, f"Active in {len(weeks)} of {elapsed} week{'s' if elapsed > 1 else ''} so far ({len(acts)} activities logged)."


def career_status(road: list[dict]):
    covered = sum(r["covered"] for r in road)
    pct = round(100 * covered / len(road)) if road else 0
    status = "Good" if pct >= 60 else "In progress" if pct >= 30 else "Needs attention"
    return status, f"{covered} of {len(road)} target skills have enough evidence ({pct}%).", pct


def wellbeing_status(st: dict):
    if st["count"] == 0:
        return "Needs attention", "No check-ins logged yet this month."
    issues = []
    if st["avg_sleep"] is not None and st["avg_sleep"] < 7:
        issues.append(f"sleep {st['avg_sleep']:.1f} h")
    if st["avg_stress"] is not None and st["avg_stress"] >= 3.5:
        issues.append(f"stress {st['avg_stress']:.1f}/5")
    if st["exercise_per_week"] < 90:
        issues.append(f"exercise {st['exercise_per_week']:.0f} min/week")
    status = "Good" if not issues else "In progress" if len(issues) == 1 else "Needs attention"
    detail = "Routine looks sustainable." if not issues else "Watch: " + ", ".join(issues) + "."
    return status, f"{st['count']} check-ins. {detail}"


def roadmap_for(db: Session, user: User, month: str) -> list[dict]:
    return rules.roadmap(user.interest, activities_until(db, user.id, month))


def readiness_for(db: Session, user: User, month: str) -> int:
    return career_status(roadmap_for(db, user, month))[2] if user.interest else 0


# ---------------------------------------------------------------- decision: monthly plan
def generate_plan_items(db: Session, user: User, month: str) -> list[dict]:
    """Top 4 skill gaps by priority + up to 2 well-being actions."""
    items = []
    for r in [r for r in roadmap_for(db, user, month) if not r["covered"]][:4]:
        items.append({"title": r["action"], "category": "career", "skill": r["skill"],
                      "reason": f"{r['skill']} is a priority skill for {user.interest} roles; current level: {r['level']}."})
    for title, reason in rules.wellbeing_actions(wellbeing_stats(db, user.id, month))[:2]:
        items.append({"title": title, "category": "wellbeing", "skill": None, "reason": reason})
    return items


def insert_plan(db: Session, user: User, month: str, items: list[dict]):
    start = (db.scalar(select(func.max(PlanItem.position)).where(PlanItem.user_id == user.id, PlanItem.month == month)) or 0) + 1
    for i, it in enumerate(items):
        db.add(PlanItem(user_id=user.id, month=month, title=it["title"], category=it.get("category"),
                        skill=it.get("skill"), reason=it.get("reason"), source=it.get("source", "rule"), position=start + i))
    db.commit()


def ensure_plan(db: Session, user: User, month: str) -> list[PlanItem]:
    if not db.scalar(select(PlanItem.id).where(PlanItem.user_id == user.id, PlanItem.month == month).limit(1)):
        insert_plan(db, user, month, generate_plan_items(db, user, month))
    return plan_rows(db, user.id, month)


def regenerate_plan(db: Session, user: User, month: str) -> list[PlanItem]:
    """Refresh rule suggestions from the latest data; keep done and custom items."""
    for p in plan_rows(db, user.id, month):
        if p.source == "rule" and not p.done:
            db.delete(p)
    db.commit()
    existing = {p.title for p in plan_rows(db, user.id, month)}
    insert_plan(db, user, month, [i for i in generate_plan_items(db, user, month) if i["title"] not in existing])
    return plan_rows(db, user.id, month)


# ---------------------------------------------------------------- output: report
def build_report(db: Session, user: User, month: str, create_plan: bool = True) -> dict:
    """create_plan=False keeps this read-only (used by the Excel sync)."""
    acts = month_activities(db, user.id, month)
    history = activities_until(db, user.id, month)
    road = rules.roadmap(user.interest, history)
    st = wellbeing_stats(db, user.id, month)
    plan = ensure_plan(db, user, month) if create_plan else plan_rows(db, user.id, month)
    ls, ld = learning_status(acts, month)
    cs, cd, pct = career_status(road)
    ws, wd = wellbeing_status(st)

    areas = {r["area"]: 0 for r in road}
    for a in history:
        if a.focus_area:
            areas.setdefault(a.focus_area, 0)
            if a.status == "completed":
                areas[a.focus_area] += rules.TYPE_WEIGHT.get(a.type, 1)

    return {
        "student": {"id": user.id, "name": user.name, "interest": user.interest, "goal": user.goal},
        "month": month,
        "metrics": {
            "learning_activities": len(acts),
            "skills_developing": len({a.skill for a in acts if a.skill}),
            "career_actions": sum(1 for p in plan if p.category == "career"),
            "wellness_checkins": st["count"],
        },
        "status": [
            {"key": "learning", "label": "Learning consistency", "status": ls, "detail": ld},
            {"key": "career", "label": "Career preparation", "status": cs, "detail": cd},
            {"key": "wellbeing", "label": "Well-being routine", "status": ws, "detail": wd},
        ],
        "career_readiness": pct,
        "readiness_change": pct - readiness_for(db, user, shift_month(month, -1)),
        "area_progress": [{"area": k, "percent": min(100, round(100 * v / rules.AREA_TARGET_SCORE))} for k, v in areas.items()],
        "strengths": [r["skill"] for r in road if r["covered"]],
        "gaps": [{"skill": r["skill"], "level": r["level"]} for r in road if not r["covered"]],
        "skill_scores": rules.skill_scores(history),
        "plan": [PlanItemOut.model_validate(p).model_dump() for p in plan],
        "wellbeing": {k: st[k] for k in ("count", "avg_sleep", "avg_stress", "avg_mood", "exercise_per_week")},
        "recent_activities": [ActivityOut.model_validate(a).model_dump(mode="json") for a in acts[:5]],
        "disclaimer": DISCLAIMER,
    }


def mentor_view(rep: dict) -> dict:
    """Mentors see the summary only: no raw well-being numbers or well-being plan items."""
    for k in ("wellbeing", "skill_scores", "recent_activities"):
        rep.pop(k, None)
    for x in rep["status"]:
        if x["key"] == "wellbeing":
            x["detail"] = "Details stay private to the student."
    rep["plan"] = [p for p in rep["plan"] if p["category"] != "wellbeing"]
    return rep


def has_share(db: Session, student_id: int, mentor_id: int) -> bool:
    return db.scalar(select(Share.id).where(Share.student_id == student_id, Share.mentor_id == mentor_id)) is not None
