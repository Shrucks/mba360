"""Excel output: a live master workbook kept in sync with PostgreSQL, plus per-student downloads.

Two ways the master workbook (exports/MBA360_Live_Data.xlsx) is kept current after every change:

* LIVE mode - if the workbook is open in Microsoft Excel, the back end writes the new data straight
  into the open window (via xlwings / AppleScript), jumps to the sheet that changed and highlights the
  new or edited row, then saves. Nobody needs to reopen anything - ideal for live demos.
* FILE mode - if Excel isn't open, the .xlsx file on disk is rewritten (atomically).

Set EXCEL_LIVE=0 to turn live mode off, EXCEL_FOLLOW=0 to stop Excel jumping to the changed sheet.
"""
import datetime as dt
import io
import os
import re
import threading
from pathlib import Path

from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import ROOT
from .db import SessionLocal
from .models import Activity, Checkin, PlanItem, Share, User
from .services import build_report, current_month, readiness_for, shift_month

EXPORT_DIR = Path(os.environ.get("EXCEL_EXPORT_DIR", ROOT / "exports"))
MASTER = EXPORT_DIR / "MBA360_Live_Data.xlsx"
LIVE_ENABLED = os.environ.get("EXCEL_LIVE", "1") != "0"
FOLLOW = os.environ.get("EXCEL_FOLLOW", "1") != "0"
FORMAT_ROWS = 2000  # conditional formats cover this many rows so live-added rows are coloured too
DATE_HEADERS = ("Date", "Joined", "Shared on")

NAVY, ACCENT = "1B2A4A", "E8A33D"
HEAD_FILL = PatternFill("solid", fgColor=NAVY)
HEAD_FONT = Font(bold=True, color="FFFFFF")
TITLE_FONT = Font(bold=True, size=16, color=NAVY)
THIN = Border(bottom=Side(style="thin", color="E3E7EF"))
STATUS_FILLS = {"Good": ("2E7D4F", "E6F4EC"), "In progress": ("B7791F", "FDF3E2"), "Needs attention": ("C0392B", "FBE9E7")}
HIGHLIGHT_RGB = (255, 228, 150)  # amber for the row that just changed

_lock = threading.Lock()
last_sync: dict = {"at": None, "rows": 0, "error": None, "mode": None}


# ================================================================ 1. collect data (shared by both writers)
def _spec(name, headers, rows, *, widths=None, pct_cols=(), heading=None, intro=None):
    start = 4 if heading else 3 if intro else 1  # header row number
    return {"name": name, "headers": headers, "rows": rows, "widths": widths or {}, "pct_cols": pct_cols,
            "heading": heading, "intro": intro, "start": start}


def collect(db: Session, only: User | None = None) -> list[dict]:
    students = [only] if only else list(db.scalars(select(User).where(User.role == "student").order_by(User.name)))
    ids = [s.id for s in students]
    names = {u.id: u.name for u in db.scalars(select(User))}
    month = current_month()
    stamp = dt.datetime.now().strftime("%d %b %Y, %H:%M:%S")
    specs = []

    dash = []
    for s in students:
        rep = build_report(db, s, month, create_plan=False)
        st = {x["key"]: x["status"] for x in rep["status"]}
        plan = rep["plan"]
        dash.append([s.name, s.email, s.interest, s.goal, rep["career_readiness"] / 100, rep["readiness_change"],
                     st["learning"], st["career"], st["wellbeing"], rep["metrics"]["learning_activities"],
                     rep["metrics"]["wellness_checkins"], f"{sum(p['done'] for p in plan)}/{len(plan)}",
                     ", ".join(rep["strengths"]), ", ".join(g["skill"] for g in rep["gaps"])])
    specs.append(_spec("Dashboard", ["Student", "Email", "Interest", "Goal", "Career readiness", "Change (pts)", "Learning",
                                     "Career prep", "Well-being", "Activities (month)", "Check-ins (month)", "Plan done",
                                     "Strengths", "Gaps"], dash,
                       widths={"Goal": 34, "Strengths": 40, "Gaps": 40}, pct_cols=(5,),
                       heading=("MBA360° — Live student data",
                                f"{dt.datetime.strptime(month, '%Y-%m'):%B %Y} · updated {stamp} · synced automatically from PostgreSQL")))

    trend = []
    for s in students:
        for i in range(3, -1, -1):
            m = shift_month(month, -i)
            first, nxt = dt.date.fromisoformat(m + "-01"), dt.date.fromisoformat(shift_month(m, 1) + "-01")
            acts = [a for a in s.activities if first <= a.date < nxt]
            if acts or not i:
                trend.append([s.name, m, len(acts), round(sum(a.hours or 0 for a in acts), 1), readiness_for(db, s, m) / 100])
    specs.append(_spec("Monthly Trend", ["Student", "Month", "Activities", "Hours", "Career readiness"], trend, pct_cols=(5,)))

    acts = db.scalars(select(Activity).where(Activity.user_id.in_(ids)).order_by(Activity.date.desc(), Activity.id.desc()))
    specs.append(_spec("Activities", ["ID", "Student", "Date", "Title", "Type", "Focus area", "Skill", "Status", "Hours", "Notes"],
                       [[a.id, names[a.user_id], a.date, a.title, a.type.title(), a.focus_area, a.skill,
                         "Completed" if a.status == "completed" else "In progress", a.hours, a.notes] for a in acts],
                       widths={"Title": 44, "Notes": 30}))
    cis = db.scalars(select(Checkin).where(Checkin.user_id.in_(ids)).order_by(Checkin.date.desc(), Checkin.id.desc()))
    specs.append(_spec("Well-being", ["ID", "Student", "Date", "Sleep (h)", "Exercise (min)", "Stress (1-5)", "Mood (1-5)", "Note"],
                       [[c.id, names[c.user_id], c.date, c.sleep_hours, c.exercise_minutes, c.stress, c.mood, c.note] for c in cis],
                       intro="Self-reported for reflection only - not a medical record. Never shared with mentors."))
    plans = db.scalars(select(PlanItem).where(PlanItem.user_id.in_(ids)).order_by(PlanItem.month.desc(), PlanItem.position, PlanItem.id))
    specs.append(_spec("Action Plans", ["ID", "Student", "Month", "Action", "Category", "Skill", "Why", "Source", "Done"],
                       [[p.id, names[p.user_id], p.month, p.title, (p.category or "").title(), p.skill, p.reason,
                         "Suggested" if p.source == "rule" else "Added by student", "Yes" if p.done else "No"] for p in plans],
                       widths={"Action": 46, "Why": 50}))
    if not only:
        naive = lambda t: t.replace(tzinfo=None) if t else None
        specs.append(_spec("Users", ["ID", "Name", "Email", "Role", "Interest", "Goal", "Joined"],
                           [[u.id, u.name, u.email, u.role.title(), u.interest, u.goal, naive(u.created_at)]
                            for u in db.scalars(select(User).order_by(User.id))]))
        specs.append(_spec("Mentor Sharing", ["ID", "Student", "Mentor", "Shared on"],
                           [[s.id, names[s.student_id], names[s.mentor_id], naive(s.created_at)] for s in db.scalars(select(Share))]))
    return specs


# ================================================================ 2a. file writer (openpyxl)
def render(specs: list[dict]) -> Workbook:
    wb = Workbook()
    wb.remove(wb.active)
    for sp in specs:
        ws = wb.create_sheet(sp["name"])
        start, headers, rows = sp["start"], sp["headers"], sp["rows"]
        if sp["heading"]:
            ws.cell(1, 1, sp["heading"][0]).font = TITLE_FONT
            ws.cell(2, 1, sp["heading"][1]).font = Font(color="6B7489")
            ws.row_dimensions[1].height = 24
        elif sp["intro"]:
            ws.cell(1, 1, sp["intro"]).font = Font(italic=True, color="6B7489")
        for c, h in enumerate(headers, 1):
            cell = ws.cell(start, c, h)
            cell.fill, cell.font, cell.alignment = HEAD_FILL, HEAD_FONT, Alignment(vertical="center")
        for r, row in enumerate(rows, start + 1):
            for c, v in enumerate(row, 1):
                cell = ws.cell(r, c, v)
                cell.border = THIN
                if c in sp["pct_cols"]:
                    cell.number_format = "0%"
                elif headers[c - 1] in DATE_HEADERS:
                    cell.number_format = "dd mmm yyyy"
        ws.freeze_panes = ws.cell(start + 1, 1)
        ws.auto_filter.ref = f"A{start}:{get_column_letter(len(headers))}{start + max(len(rows), 1)}"
        rng = f"A{start + 1}:{get_column_letter(len(headers))}{start + FORMAT_ROWS}"
        for label, (fg, bg) in STATUS_FILLS.items():
            ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=[f'"{label}"'],
                                                          fill=PatternFill("solid", fgColor=bg), font=Font(color=fg, bold=True)))
        for i, h in enumerate(headers, 1):
            longest = max([len(str(h))] + [len(str(r[i - 1])) for r in rows[:500] if r[i - 1] is not None])
            ws.column_dimensions[get_column_letter(i)].width = sp["widths"].get(h, min(max(10, longest + 2), 60))
        ws.sheet_properties.tabColor = ACCENT if sp["name"] == "Dashboard" else NAVY
    return wb


def _write_file(specs):
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    tmp = MASTER.with_suffix(".tmp.xlsx")
    render(specs).save(tmp)
    os.replace(tmp, MASTER)


# ================================================================ 2b. live writer (workbook open in Excel)
def _open_book():
    """The master workbook if it is open in a running Excel, else None (never launches Excel)."""
    if not LIVE_ENABLED:
        return None
    try:
        import xlwings as xw
        apps = list(xw.apps)
        for app in apps:
            for book in app.books:
                if book.name == MASTER.name:
                    last_sync["live_note"] = None
                    return book
        last_sync["live_note"] = "Excel is running but the workbook isn't open" if apps else "Excel isn't running"
    except Exception as e:  # e.g. macOS hasn't allowed this process to control Excel yet
        detail = ""
        try:
            import appscript  # noqa: F401  (surface the real import problem, if that's what it is)
            import psutil  # noqa: F401
        except Exception as ie:
            detail = f" [{type(ie).__name__}: {ie}]"
        last_sync["live_note"] = f"Can't control Excel: {type(e).__name__}: {e}{detail}"
    return None


def _cell(v):
    """Python value -> something AppleScript/Excel accepts (no None, datetimes not dates)."""
    if v is None:
        return ""
    if isinstance(v, dt.date) and not isinstance(v, dt.datetime):
        return dt.datetime.combine(v, dt.time())
    return v


_pushed: dict = {}         # sheet name -> rows last written into the open workbook (skip unchanged sheets)
_highlighted: dict = {}    # sheet name -> row number currently highlighted


def _push_live(book, specs, focus):
    """Write straight into the open workbook using raw Excel calls (~20 ms each)."""
    existing = {s.name for s in book.sheets}
    if not _pushed.get("__book__") == book.fullname:   # workbook reopened -> forget the cache
        _pushed.clear()
        _highlighted.clear()
        _pushed["__book__"] = book.fullname
    for sp in specs:
        name, start, width = sp["name"], sp["start"], len(sp["headers"])
        sh = book.sheets[name] if name in existing else book.sheets.add(name, after=book.sheets[-1])
        if sp["heading"]:
            sh.range((2, 1)).api.value.set(sp["heading"][1])
        data = [[_cell(v) for v in row] for row in sp["rows"]]
        prev = _pushed.get(name)
        if prev == data:
            continue
        prev_len = len(prev) if prev is not None else max(sh.used_range.last_cell.row - start, 0)
        if prev is None:
            sh.range((start, 1), (start, width)).api.value.set([sp["headers"]])
        if data:
            end = start + len(data)
            sh.range((start + 1, 1), (end, width)).api.value.set(data)
            if len(data) != prev_len:
                for c, h in enumerate(sp["headers"], 1):
                    fmt = "0%" if c in sp["pct_cols"] else "dd mmm yyyy" if h in DATE_HEADERS else None
                    if fmt:
                        sh.range((start + 1, c), (end, c)).api.number_format.set(fmt)
        if prev_len > len(data):
            sh.range((start + 1 + len(data), 1), (start + prev_len, width)).api.clear_contents()
        _pushed[name] = data
    if focus and FOLLOW:
        _highlight(book, specs, focus)
    book.api.save()


def _highlight(book, specs, focus):
    """Jump to the sheet that changed and highlight the new or edited row."""
    sheet_name, row_id = focus
    sp = next((s for s in specs if s["name"] == sheet_name), None)
    if not sp:
        return
    sh = book.sheets[sheet_name]
    width = len(sp["headers"])
    for name, r in list(_highlighted.items()):  # remove the previous highlight
        w = len(next((s["headers"] for s in specs if s["name"] == name), sp["headers"]))
        book.sheets[name].range((r, 1), (r, w)).api.interior_object.color_index.set(-4142)  # xlColorIndexNone
        _highlighted.pop(name)
    sh.api.activate_object()
    rows, start = sp["rows"], sp["start"]
    if not rows or row_id == -1:  # -1: something was deleted, nothing to highlight
        return
    if sp["headers"][0] == "ID":
        target = row_id if row_id is not None else max(r[0] for r in rows)
        idx = next((i for i, r in enumerate(rows) if r[0] == target), None)
    else:
        idx = 0
    if idx is None:
        return
    r = start + 1 + idx
    sh.range((r, 1), (r, width)).api.interior_object.color.set(list(HIGHLIGHT_RGB))
    sh.range((r, 1)).api.select()
    _highlighted[sheet_name] = r


# ================================================================ public API
FOCUS_BY_PATH = [("/api/activities", "Activities"), ("/api/checkins", "Well-being"), ("/api/plan", "Action Plans"),
                 ("/api/auth/register", "Users"), ("/api/me", "Dashboard"), ("/api/shares", "Mentor Sharing"),
                 ("/api/excel/sync", "Dashboard")]


def focus_for(method: str, path: str):
    """Which sheet/row a request changed, e.g. ('Activities', 12); None id = newest row; -1 = no highlight."""
    for prefix, sheet in FOCUS_BY_PATH:
        if path.startswith(prefix):
            m = re.match(re.escape(prefix) + r"/(\d+)$", path)
            if method == "DELETE":
                return sheet, -1
            if method == "PUT" and m:
                return sheet, int(m.group(1))
            return sheet, None
    return None


def student_workbook_bytes(db: Session, user: User) -> bytes:
    buf = io.BytesIO()
    render(collect(db, only=user)).save(buf)
    return buf.getvalue()


def sync_master(focus=None) -> dict:
    """Bring the master workbook up to date: live into open Excel if possible, else rewrite the file."""
    with _lock:
        db = SessionLocal()
        try:
            specs = collect(db)
            error, mode = None, "file"
            book = _open_book()
            if book is not None:
                try:
                    _push_live(book, specs, focus)
                    mode = "live"
                except Exception as e:  # Excel busy / automation not allowed -> fall back to the file
                    error = f"Live Excel update failed ({e}); saved the file instead"
            if mode == "file":
                _write_file(specs)
            last_sync.update(at=dt.datetime.now().isoformat(timespec="seconds"),
                             rows=sum(len(s["rows"]) for s in specs), mode=mode, error=error)
        except Exception as e:  # never break the API because of the spreadsheet
            last_sync.update(error=str(e))
        finally:
            db.close()
    return dict(last_sync, path=str(MASTER))


def sync_in_background(focus=None):
    threading.Thread(target=sync_master, kwargs={"focus": focus}, daemon=True).start()


def excel_is_open() -> bool:
    return _open_book() is not None
