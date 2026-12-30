from pydantic import Field

from app.domains.auth.schemas.common_schemas import CredentialsRequest


class SignupRequest(CredentialsRequest):
    name: str = Field(min_length=1, max_length=30)
