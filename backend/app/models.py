"""PostgreSQL schema: the central student profile (MIS 'database' stage)."""
import datetime as dt

from sqlalchemy import (Boolean, CheckConstraint, Date, DateTime, Float, ForeignKey, Index, Integer, String, Text,
                        UniqueConstraint, func)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


class User(Base):
    __tablename__ = "users"
    __table_args__ = (CheckConstraint("role IN ('student','mentor')", name="ck_users_role"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(10), default="student")
    interest: Mapped[str | None] = mapped_column(String(40))
    goal: Mapped[str | None] = mapped_column(String(300))
    baseline_skills: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    activities: Mapped[list["Activity"]] = relationship(back_populates="user", cascade="all, delete-orphan", passive_deletes=True)


class Activity(Base):
    __tablename__ = "activities"
    __table_args__ = (
        CheckConstraint("type IN ('course','project','certificate','event','practice')", name="ck_activities_type"),
        CheckConstraint("status IN ('completed','in_progress')", name="ck_activities_status"),
        CheckConstraint("hours >= 0", name="ck_activities_hours"),
        Index("ix_activities_user_date", "user_id", "date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(200))
    type: Mapped[str] = mapped_column(String(20))
    focus_area: Mapped[str | None] = mapped_column(String(40))
    skill: Mapped[str | None] = mapped_column(String(80))
    status: Mapped[str] = mapped_column(String(20), default="completed")
    hours: Mapped[float] = mapped_column(Float, default=0)
    date: Mapped[dt.date] = mapped_column(Date)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    user: Mapped[User] = relationship(back_populates="activities")


class Checkin(Base):
    __tablename__ = "checkins"
    __table_args__ = (
        CheckConstraint("sleep_hours IS NULL OR sleep_hours BETWEEN 0 AND 24", name="ck_checkins_sleep"),
        CheckConstraint("exercise_minutes IS NULL OR exercise_minutes BETWEEN 0 AND 600", name="ck_checkins_exercise"),
        CheckConstraint("stress IS NULL OR stress BETWEEN 1 AND 5", name="ck_checkins_stress"),
        CheckConstraint("mood IS NULL OR mood BETWEEN 1 AND 5", name="ck_checkins_mood"),
        Index("ix_checkins_user_date", "user_id", "date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    date: Mapped[dt.date] = mapped_column(Date)
    sleep_hours: Mapped[float | None] = mapped_column(Float)
    exercise_minutes: Mapped[int | None] = mapped_column(Integer)
    stress: Mapped[int | None] = mapped_column(Integer)
    mood: Mapped[int | None] = mapped_column(Integer)
    note: Mapped[str | None] = mapped_column(Text)


class PlanItem(Base):
    __tablename__ = "plan_items"
    __table_args__ = (Index("ix_plan_items_user_month", "user_id", "month"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    month: Mapped[str] = mapped_column(String(7))           # YYYY-MM
    title: Mapped[str] = mapped_column(String(200))
    category: Mapped[str | None] = mapped_column(String(20))  # career | wellbeing | custom
    skill: Mapped[str | None] = mapped_column(String(80))
    reason: Mapped[str | None] = mapped_column(Text)
    source: Mapped[str] = mapped_column(String(10), default="rule")  # rule | custom
    done: Mapped[bool] = mapped_column(Boolean, default=False)
    position: Mapped[int] = mapped_column(Integer, default=0)


class Share(Base):
    """Consent record: a student lets a mentor see their summary."""
    __tablename__ = "shares"
    __table_args__ = (UniqueConstraint("student_id", "mentor_id", name="uq_shares_pair"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    mentor_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
