from datetime import datetime
from uuid import UUID, uuid7

from pydantic import EmailStr
from sqlalchemy import Index
from sqlalchemy.dialects.postgresql import INET
from sqlmodel import DateTime, Field, SQLModel

from app.utils.datetime_utils import utc_now


class LoginAttempt(SQLModel, table=True):
    __tablename__ = "login_attempts"
    __table_args__ = (
        Index("ix_login_attempts_email_attempted_at", "email", "attempted_at"),
        Index("ix_login_attempts_ip_attempted_at", "ip", "attempted_at"),
    )

    id: UUID = Field(default_factory=uuid7, primary_key=True)
    email: EmailStr = Field(max_length=254)
    ip: str = Field(sa_type=INET)
    attempted_at: datetime = Field(
        default_factory=utc_now, sa_type=DateTime(timezone=True)
    )
