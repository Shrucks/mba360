from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Activity, Checkin, User
from ..schemas import ActivityIn, ActivityOut, CheckinIn, CheckinOut
from ..security import student_user
from ..services import month_activities, month_param, wellbeing_stats

router = APIRouter(tags=["Input: learning log & well-being"])


@router.get("/activities", response_model=list[ActivityOut], summary="Learning activities for a month")
def list_activities(month: str = Depends(month_param), user: User = Depends(student_user), db: Session = Depends(get_db)):
    return month_activities(db, user.id, month)


@router.post("/activities", response_model=ActivityOut, status_code=201, summary="Log an activity")
def add_activity(body: ActivityIn, user: User = Depends(student_user), db: Session = Depends(get_db)):
    a = Activity(user_id=user.id, **body.model_dump())
    db.add(a)
    db.commit()
    return a


def _own_activity(db, user, aid) -> Activity:
    a = db.get(Activity, aid)
    if not a or a.user_id != user.id:
        raise HTTPException(404, "Activity not found")
    return a


@router.put("/activities/{aid}", response_model=ActivityOut, summary="Edit an activity")
def edit_activity(aid: int, body: ActivityIn, user: User = Depends(student_user), db: Session = Depends(get_db)):
    a = _own_activity(db, user, aid)
    for k, v in body.model_dump().items():
        setattr(a, k, v)
    db.commit()
    return a


@router.delete("/activities/{aid}", status_code=204, summary="Delete an activity")
def delete_activity(aid: int, user: User = Depends(student_user), db: Session = Depends(get_db)):
    db.delete(_own_activity(db, user, aid))
    db.commit()
    return Response(status_code=204)


@router.get("/checkins", summary="Well-being check-ins and monthly averages")
def list_checkins(month: str = Depends(month_param), user: User = Depends(student_user), db: Session = Depends(get_db)):
    st = wellbeing_stats(db, user.id, month)
    rows = st.pop("checkins")
    return {"checkins": [CheckinOut.model_validate(c).model_dump(mode="json") for c in rows], "stats": st}


@router.post("/checkins", response_model=CheckinOut, status_code=201, summary="Add a check-in")
def add_checkin(body: CheckinIn, user: User = Depends(student_user), db: Session = Depends(get_db)):
    c = Checkin(user_id=user.id, **body.model_dump())
    db.add(c)
    db.commit()
    return c


@router.delete("/checkins/{cid}", status_code=204, summary="Delete a check-in")
def delete_checkin(cid: int, user: User = Depends(student_user), db: Session = Depends(get_db)):
    c = db.get(Checkin, cid)
    if not c or c.user_id != user.id:
        raise HTTPException(404, "Check-in not found")
    db.delete(c)
    db.commit()
    return Response(status_code=204)
