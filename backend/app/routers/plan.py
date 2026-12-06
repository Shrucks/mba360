from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import PlanItem, User
from ..schemas import MonthIn, PlanItemIn, PlanItemOut, PlanItemUpdate
from ..security import student_user
from ..services import current_month, ensure_plan, insert_plan, month_param, regenerate_plan

router = APIRouter(prefix="/plan", tags=["Decision & feedback: monthly plan"])


@router.get("", response_model=list[PlanItemOut], summary="This month's action plan (generated on first view)")
def get_plan(month: str = Depends(month_param), user: User = Depends(student_user), db: Session = Depends(get_db)):
    return ensure_plan(db, user, month)


@router.post("", response_model=list[PlanItemOut], status_code=201, summary="Add your own action")
def add_item(body: PlanItemIn, user: User = Depends(student_user), db: Session = Depends(get_db)):
    month = body.month or current_month()
    ensure_plan(db, user, month)
    insert_plan(db, user, month, [{"title": body.title.strip(), "category": body.category or "custom",
                                    "reason": "Added by you.", "source": "custom"}])
    return ensure_plan(db, user, month)


@router.post("/regenerate", response_model=list[PlanItemOut], summary="Refresh suggestions from latest data")
def regenerate(body: MonthIn, user: User = Depends(student_user), db: Session = Depends(get_db)):
    return regenerate_plan(db, user, body.month or current_month())


def _own(db, user, pid) -> PlanItem:
    p = db.get(PlanItem, pid)
    if not p or p.user_id != user.id:
        raise HTTPException(404, "Plan item not found")
    return p


@router.put("/{pid}", response_model=PlanItemOut, summary="Tick off or rename an action")
def update_item(pid: int, body: PlanItemUpdate, user: User = Depends(student_user), db: Session = Depends(get_db)):
    p = _own(db, user, pid)
    if body.title is not None:
        p.title = body.title.strip()
    if body.done is not None:
        p.done = body.done
    db.commit()
    return p


@router.delete("/{pid}", status_code=204, summary="Remove an action")
def delete_item(pid: int, user: User = Depends(student_user), db: Session = Depends(get_db)):
    db.delete(_own(db, user, pid))
    db.commit()
    return Response(status_code=204)
