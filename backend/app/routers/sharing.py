from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Share, User
from ..schemas import ShareIn, ShareOut
from ..security import mentor_user, student_user
from ..services import build_report, has_share, mentor_view, month_param, current_month

router = APIRouter(tags=["Consent-based mentor sharing"])


def _shares(db, user):
    rows = db.execute(select(User, Share.created_at).join(Share, Share.mentor_id == User.id).where(Share.student_id == user.id))
    return [ShareOut(id=u.id, name=u.name, email=u.email, created_at=c) for u, c in rows]


@router.get("/shares", response_model=list[ShareOut], summary="Mentors I share my summary with")
def list_shares(user: User = Depends(student_user), db: Session = Depends(get_db)):
    return _shares(db, user)


@router.post("/shares", response_model=list[ShareOut], status_code=201, summary="Share my summary with a mentor")
def add_share(body: ShareIn, user: User = Depends(student_user), db: Session = Depends(get_db)):
    mentor = db.scalar(select(User).where(User.email == body.email.lower(), User.role == "mentor"))
    if not mentor:
        raise HTTPException(404, "No mentor account with that email")
    if not has_share(db, user.id, mentor.id):
        db.add(Share(student_id=user.id, mentor_id=mentor.id))
        db.commit()
    return _shares(db, user)


@router.delete("/shares/{mentor_id}", status_code=204, summary="Revoke a mentor's access")
def revoke_share(mentor_id: int, user: User = Depends(student_user), db: Session = Depends(get_db)):
    db.execute(delete(Share).where(Share.student_id == user.id, Share.mentor_id == mentor_id))
    db.commit()
    return Response(status_code=204)


@router.get("/mentor/students", summary="Students who shared with me")
def mentor_students(user: User = Depends(mentor_user), db: Session = Depends(get_db)):
    students = db.scalars(select(User).join(Share, Share.student_id == User.id).where(Share.mentor_id == user.id))
    out = []
    for s in students:
        rep = mentor_view(build_report(db, s, current_month()))
        out.append({"id": s.id, "name": s.name, "interest": s.interest, "status": rep["status"],
                    "career_readiness": rep["career_readiness"]})
    return out


@router.get("/mentor/students/{sid}/report", summary="A shared student's summary (privacy-filtered)")
def mentor_report(sid: int, month: str = Depends(month_param), user: User = Depends(mentor_user), db: Session = Depends(get_db)):
    if not has_share(db, sid, user.id):
        raise HTTPException(403, "This student has not shared their summary with you")
    return mentor_view(build_report(db, db.get(User, sid), month))
