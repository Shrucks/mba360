"""Request/response models - validation is the 'validate' step of MIS processing."""
import datetime as dt
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from . import rules

EmailStr = Annotated[str, Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=254)]
ActivityType = Literal["course", "project", "certificate", "event", "practice"]


def _not_future(v: dt.date) -> dt.date:
    if v > dt.date.today():
        raise ValueError("Date can't be in the future")
    return v


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---- auth / users
class RegisterIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    role: Literal["student", "mentor"] = "student"
    interest: str | None = None
    goal: str | None = Field(None, max_length=300)
    baseline_skills: str | None = None

    @field_validator("interest")
    @classmethod
    def known_interest(cls, v):
        if v and v not in rules.INTERESTS:
            raise ValueError("Unknown career interest")
        return v or None


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class UserOut(ORM):
    id: int
    name: str
    email: str
    role: str
    interest: str | None
    goal: str | None
    baseline_skills: str | None


class TokenOut(BaseModel):
    token: str
    user: UserOut


class ProfileIn(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=120)
    interest: str | None = None
    goal: str | None = Field(None, max_length=300)
    baseline_skills: str | None = None

    @field_validator("interest")
    @classmethod
    def known_interest(cls, v):
        if v is not None and v not in rules.INTERESTS:
            raise ValueError("Unknown career interest")
        return v


# ---- activities
class ActivityIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    type: ActivityType
    focus_area: str | None = None
    skill: str | None = Field(None, max_length=80)
    status: Literal["completed", "in_progress"] = "completed"
    hours: float = Field(0, ge=0, le=1000)
    date: dt.date
    notes: str | None = None

    @field_validator("date")
    @classmethod
    def not_future(cls, v):
        return _not_future(v)

    @field_validator("skill", "focus_area", "notes")
    @classmethod
    def blank_to_none(cls, v):
        return v.strip() or None if isinstance(v, str) else v


class ActivityOut(ORM):
    id: int
    title: str
    type: str
    focus_area: str | None
    skill: str | None
    status: str
    hours: float
    date: dt.date
    notes: str | None


# ---- well-being
class CheckinIn(BaseModel):
    date: dt.date
    sleep_hours: float | None = Field(None, ge=0, le=24)
    exercise_minutes: int | None = Field(None, ge=0, le=600)
    stress: int | None = Field(None, ge=1, le=5)
    mood: int | None = Field(None, ge=1, le=5)
    note: str | None = None

    @field_validator("date")
    @classmethod
    def not_future(cls, v):
        return _not_future(v)


class CheckinOut(ORM):
    id: int
    date: dt.date
    sleep_hours: float | None
    exercise_minutes: int | None
    stress: int | None
    mood: int | None
    note: str | None


# ---- plan
class PlanItemOut(ORM):
    id: int
    month: str
    title: str
    category: str | None
    skill: str | None
    reason: str | None
    source: str
    done: bool


class PlanItemIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    month: str | None = Field(None, pattern=r"^\d{4}-\d{2}$")
    category: str | None = "custom"


class PlanItemUpdate(BaseModel):
    title: str | None = Field(None, min_length=1, max_length=200)
    done: bool | None = None


class MonthIn(BaseModel):
    month: str | None = Field(None, pattern=r"^\d{4}-\d{2}$")


# ---- sharing
class ShareIn(BaseModel):
    email: EmailStr


class ShareOut(BaseModel):
    id: int
    name: str
    email: str
    created_at: dt.datetime
