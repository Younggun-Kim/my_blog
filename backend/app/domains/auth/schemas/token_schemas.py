from typing import Literal

from pydantic import AwareDatetime, BaseModel, Field


class RefreshTokenRequest(BaseModel):
    refresh_token: str = Field(min_length=1, max_length=200)


class TokenResponse(BaseModel):
    """앱에 본문으로 돌려주는 토큰."""

    access_token: str
    # None이면 앱은 가지고 있는 리프레시 토큰을 바꾸지 않는다
    refresh_token: str | None
    token_type: Literal["bearer"] = "bearer"
    # 액세스 토큰의 남은 수명(초)
    expires_in: int
    refresh_expires_at: AwareDatetime
