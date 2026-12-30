from pydantic import Field, PostgresDsn, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", ".env.local"), extra="ignore")

    cors_origins: list[str] = ["http://localhost:3000"]
    database_url: PostgresDsn
    # HS256 서명 키. 32자 이상의 무작위 값
    jwt_secret: SecretStr = Field(min_length=32)
    # 액세스 쿠키의 Domain. 로컬에서는 비워 둔다
    cookie_domain: str | None = None
    # ALB 뒤(운영)에서만 켠다. 클라이언트 IP를 X-Forwarded-For에서 읽는다
    trust_forwarded_for: bool = False


settings = Settings()
