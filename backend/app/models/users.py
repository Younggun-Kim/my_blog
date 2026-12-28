from datetime import datetime
from uuid import UUID, uuid7

from pydantic import EmailStr
from sqlalchemy import CheckConstraint, DateTime, Text
from sqlmodel import Field, SQLModel

from app.utils.datetime_utils import utc_now


class User(SQLModel, table=True):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("char_length(name) >= 1", name="ck_users_name_not_empty"),
    )

    id: UUID = Field(default_factory=uuid7, primary_key=True)
    email: EmailStr = Field(max_length=254, unique=True)
    password_hash: str = Field(sa_type=Text)
    name: str = Field(max_length=30)
    bio: str = Field(default="", max_length=160)
    profile_image_key: str | None = Field(default=None, sa_type=Text)
    created_at: datetime = Field(
        default_factory=utc_now, sa_type=DateTime(timezone=True)
    )
    updated_at: datetime = Field(
        default_factory=utc_now,
        sa_type=DateTime(timezone=True),
        sa_column_kwargs={"onupdate": utc_now},
    )
