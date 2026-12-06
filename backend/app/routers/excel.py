import datetime as dt
import platform
import subprocess

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from ..db import get_db
from ..excel import MASTER, excel_is_open, last_sync, student_workbook_bytes, sync_master
from ..models import User
from ..security import current_user, student_user

router = APIRouter(prefix="/excel", tags=["Excel export"])
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


@router.get("/status", summary="Where the live workbook is and when it was last synced")
def status(_user: User = Depends(current_user)):
    return dict(last_sync, path=str(MASTER), file="exports/" + MASTER.name, exists=MASTER.exists(), excel_open=excel_is_open())


@router.post("/sync", summary="Rewrite the live workbook from the database now")
def sync_now(_user: User = Depends(current_user)):
    return sync_master(focus=("Dashboard", None))


@router.post("/open", summary="Open the live workbook in Microsoft Excel on this computer (macOS)")
def open_in_excel(_user: User = Depends(current_user)):
    if platform.system() != "Darwin":
        raise HTTPException(400, "Opening Excel from the app is only supported on macOS")
    if not MASTER.exists():
        sync_master()
    if subprocess.run(["open", "-a", "Microsoft Excel", str(MASTER)]).returncode != 0:
        raise HTTPException(500, "Couldn't open Microsoft Excel")
    return {"opened": str(MASTER)}


@router.get("/my-data.xlsx", summary="Download my own data as an Excel workbook", response_class=Response)
def my_workbook(user: User = Depends(student_user), db: Session = Depends(get_db)):
    name = f"MBA360_{user.name.replace(' ', '_')}_{dt.date.today():%Y-%m-%d}.xlsx"
    return Response(student_workbook_bytes(db, user), media_type=XLSX,
                    headers={"Content-Disposition": f'attachment; filename="{name}"'})
