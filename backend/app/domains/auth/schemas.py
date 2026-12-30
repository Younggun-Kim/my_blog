from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, SecretStr, field_validator


class SignupRequest(BaseModel):
    email: EmailStr = Field(max_length=254)
    password: SecretStr = Field(min_length=8, max_length=64)
    name: str = Field(min_length=1, max_length=30)

    @field_validator("email")
    @classmethod
    def lower_email(cls, v: str) -> str:
        return v.lower()


class SignUpResponse(BaseModel):
    id: UUID
    email: str
    name: str


class LoginRequest(BaseModel):
    email: EmailStr = Field(max_length=254)
    password: SecretStr = Field(min_length=8, max_length=64)

    @field_validator("email")
    @classmethod
    def lower_email(cls, v: str) -> str:
        return v.lower()
