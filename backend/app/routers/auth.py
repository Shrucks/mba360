from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import User
from ..schemas import LoginIn, ProfileIn, RegisterIn, TokenOut, UserOut
from ..security import current_user, hash_password, make_token, verify_password

router = APIRouter(tags=["Auth & profile"])


@router.post("/auth/register", response_model=TokenOut, status_code=201, summary="Create an account")
def register(body: RegisterIn, db: Session = Depends(get_db)):
    email = body.email.lower()
    if db.scalar(select(User.id).where(User.email == email)):
        raise HTTPException(409, "An account with this email already exists")
    user = User(name=body.name.strip(), email=email, password_hash=hash_password(body.password), role=body.role,
                interest=body.interest if body.role == "student" else None, goal=body.goal, baseline_skills=body.baseline_skills)
    db.add(user)
    db.commit()
    return {"token": make_token(user.id), "user": user}


@router.post("/auth/login", response_model=TokenOut, summary="Sign in")
def login(body: LoginIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if not user or not verify_password(user.password_hash, body.password):
        raise HTTPException(401, "Incorrect email or password")
    return {"token": make_token(user.id), "user": user}


@router.get("/me", response_model=UserOut, summary="Current user")
def me(user: User = Depends(current_user)):
    return user


@router.put("/me", response_model=UserOut, summary="Update profile and goals (Set up step)")
def update_me(body: ProfileIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(user, k, v.strip() if isinstance(v, str) else v)
    db.commit()
    return user
