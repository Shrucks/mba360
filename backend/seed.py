"""Reset all data and load the demo: a Finance student with three months of history, plus a mentor.

Run:  ../.venv/bin/python seed.py      (from backend/)
Demo logins (local test accounts only):
  student  demo@mba360.test   / demo1234
  mentor   mentor@mba360.test / mentor1234
"""
import datetime as dt

from sqlalchemy import text

from app.db import SessionLocal
from app.models import Activity, Checkin, PlanItem, Share, User
from app.security import hash_password

today = dt.date.today()
m0 = today.replace(day=1)                                  # this month
m1 = (m0 - dt.timedelta(days=1)).replace(day=1)            # last month
m2 = (m1 - dt.timedelta(days=1)).replace(day=1)            # two months ago


def day(base, d):
    """A date in `base` month, never later than today."""
    return min(base.replace(day=min(d, 28)), today)


def mkey(base):
    return base.strftime("%Y-%m")


ACTIVITIES = [
    # (month, day, title, type, area, skill, status, hours)
    (m2, 3, "Financial Accounting (core course)", "course", "Finance", "Financial Accounting", "completed", 30),
    (m2, 9, "Excel basics workshop", "practice", "Analytics", "Excel & Power BI", "completed", 4),
    (m2, 16, "Business communication assignment", "practice", "Communication", "Communication", "completed", 3),
    (m2, 24, "Orientation: Finance club intro", "event", "Finance", None, "completed", 2),
    (m1, 2, "Finance case project: cash-flow analysis", "project", "Finance", "Financial Accounting", "completed", 12),
    (m1, 8, "Team lead: marketing simulation", "project", "Leadership", "Leadership", "completed", 8),
    (m1, 14, "CFO guest lecture: capital allocation", "event", "Finance", "Industry Exposure", "completed", 2),
    (m1, 19, "Peer presentation on quarterly results", "practice", "Communication", "Communication", "completed", 2),
    (m1, 25, "Corporate Finance lectures", "course", "Finance", "Financial Modelling", "in_progress", 10),
    (m0, 1, "Finance club networking evening", "event", "Finance", "Industry Exposure", "completed", 3),
    (m0, 3, "Corporate Finance lectures (contd.)", "course", "Finance", "Financial Modelling", "in_progress", 6),
    (m0, 4, "Power BI intro video series", "practice", "Analytics", "Excel & Power BI", "in_progress", 2),
    (m0, 5, "Read: McKinsey Valuation, ch. 1-3", "practice", "Finance", "Valuation", "in_progress", 4),
]

CHECKINS = [
    # (month, day, sleep, exercise_min, stress, mood)
    (m2, 2, 7.5, 45, 2, 4), (m2, 6, 7.0, 30, 2, 4), (m2, 10, 7.5, 40, 3, 4), (m2, 14, 7.0, 0, 2, 4),
    (m2, 18, 7.5, 50, 2, 5), (m2, 22, 7.0, 30, 3, 4), (m2, 26, 7.5, 45, 2, 4),
    (m1, 2, 7.0, 30, 3, 4), (m1, 5, 6.5, 30, 3, 4), (m1, 9, 6.5, 0, 3, 3), (m1, 12, 6.0, 20, 4, 3),
    (m1, 16, 6.0, 0, 4, 3), (m1, 19, 5.5, 0, 4, 2), (m1, 23, 6.0, 25, 4, 3), (m1, 27, 6.5, 30, 3, 3),
    (m0, 1, 6.0, 20, 4, 3), (m0, 2, 5.5, 0, 4, 3), (m0, 3, 6.5, 30, 3, 4), (m0, 4, 7.0, 0, 3, 4),
    (m0, 5, 6.0, 25, 4, 3),
]

PAST_PLANS = [
    # (month, title, category, skill, reason, done)
    (m2, "Complete a financial accounting module", "career", "Financial Accounting", "Foundation skill for Finance roles.", 1),
    (m2, "Practise Excel / Power BI with a finance dataset", "career", "Excel & Power BI", "Priority skill for Finance roles.", 1),
    (m2, "Join a case competition or lead a team project", "career", "Leadership", "Universal skill: leadership.", 0),
    (m2, "Keep your current well-being routine", "wellbeing", None, "Sleep, stress and activity look sustainable.", 1),
    (m1, "Join a case competition or lead a team project", "career", "Leadership", "Carried over from last month.", 1),
    (m1, "Attend a finance industry session", "career", "Industry Exposure", "Priority skill for Finance roles.", 1),
    (m1, "Complete a financial modelling module", "career", "Financial Modelling", "Top priority skill for Finance roles.", 0),
    (m1, "Build a valuation mini-project", "career", "Valuation", "Priority skill for Finance roles.", 0),
    (m1, "Set a sleep routine: aim for 7+ hours", "wellbeing", None, "Sleep dropped during exam weeks.", 0),
]


def main():
    from app.excel import _lock
    with _lock:  # wait for any in-flight Excel sync before wiping tables
        _load()
    from app.excel import sync_master
    sync_master()  # refresh the live Excel workbook
    print("Seeded PostgreSQL demo data\n  student: demo@mba360.test / demo1234\n  mentor:  mentor@mba360.test / mentor1234\n  Excel:   exports/MBA360_Live_Data.xlsx")


def _load():
    db = SessionLocal()
    db.execute(text("TRUNCATE users, activities, checkins, plan_items, shares RESTART IDENTITY CASCADE"))
    student = User(name="Aarav Sharma", email="demo@mba360.test", password_hash=hash_password("demo1234"), role="student",
                   interest="Finance", goal="Prepare for corporate finance roles",
                   baseline_skills="Financial accounting, Excel basics")
    mentor = User(name="Prof. Mentor", email="mentor@mba360.test", password_hash=hash_password("mentor1234"), role="mentor")
    db.add_all([student, mentor])
    db.flush()
    db.add(Share(student_id=student.id, mentor_id=mentor.id))
    db.add_all(Activity(user_id=student.id, date=day(m, d), title=t, type=ty, focus_area=fa, skill=sk, status=st, hours=h)
               for m, d, t, ty, fa, sk, st, h in ACTIVITIES)
    db.add_all(Checkin(user_id=student.id, date=day(m, d), sleep_hours=sl, exercise_minutes=ex, stress=s, mood=mo)
               for m, d, sl, ex, s, mo in CHECKINS)
    db.add_all(PlanItem(user_id=student.id, month=mkey(m), title=t, category=c, skill=sk, reason=r, done=bool(done), position=i)
               for i, (m, t, c, sk, r, done) in enumerate(PAST_PLANS))
    db.commit()
    db.close()


if __name__ == "__main__":
    main()
