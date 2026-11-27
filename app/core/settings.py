from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env.dev", extra="ignore")

    APP_NAME: str = "StudDocs"
    DEBUG: bool = False

    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_DB: str
    POSTGRES_HOST: str = "db"
    POSTGRES_PORT: int = 5432

    JWT_SECRET: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_TTL_MIN: int = 60
    INVITE_TTL_HOURS: int = 72

    AUTH_COOKIE_NAME: str = "access_token"
    COOKIE_SECURE: bool = False

    STORAGE_DIR: str = "/data/files"

    SEED_DEAN_EMAIL: str = "dean@studocs.local"
    SEED_DEAN_PASSWORD: str = ""
    SEED_STUDENT_PASSWORD: str = ""

    # ── Mail ────────────────────────────────────────────────────────────────
    # Any SMTP server works; switching it is configuration only (full guide: MAIL_SETUP.md).
    #   Gmail:       smtp.gmail.com, 587, starttls, user = address, password = app password
    #   University:  host/port from IT; starttls (587) | ssl (465) | none (internal relay, 25)
    #   No auth:     leave SMTP_USER and SMTP_PASSWORD empty
    # Check with:    python -m app.jobs.test_mail you@example.org
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_SECURITY: Literal["starttls", "ssl", "none"] = "starttls"
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = ""  # empty -> SMTP_USER
    # Comma-separated recipient domains that are never mailed (demo accounts would only bounce).
    MAIL_SKIP_DOMAINS: str = "stud.example.kz"

    WHATSAPP_PROVIDER: str = ""
    FRONTEND_URL: str = "http://localhost:3000"

    @property
    def async_db_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    @property
    def sync_db_url(self) -> str:
        return (
            f"postgresql+psycopg2://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )


settings = Settings()
