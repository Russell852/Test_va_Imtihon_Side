from functools import lru_cache

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEV_TUNNEL_ORIGIN_REGEX = r"https://[a-z0-9-]+\.[a-z0-9-]+\.devtunnels\.ms"


class Settings(BaseSettings):
    """App config from env vars (and backend/.env or ../.env for local dev)."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"), env_file_encoding="utf-8", extra="ignore"
    )

    app_env: str = "development"
    database_url: str = "postgresql+psycopg://exampro:exampro@localhost:5432/exampro"
    test_database_url: str = "postgresql+psycopg://exampro:exampro@localhost:5433/exampro_test"
    # Comma-separated list of allowed browser origins.
    cors_origins: str = "http://localhost:3000"
    # Extra origins as a regex (e.g. temporary tunnels). Unset in development = VS Code
    # port forwarding (dev tunnels) is allowed; unset elsewhere = no regex.
    cors_origin_regex: str | None = None

    # Auth. JWT_SECRET must be set (long random string) outside development.
    jwt_secret: str = ""
    jwt_expire_hours: int = 12
    # Secret code a teacher types on the register form. Empty = teacher signup disabled.
    teacher_signup_code: str = ""
    # Seconds between sweeps that close overdue attempts. 0 = off (tests).
    attempt_sweep_seconds: int = 60

    # Judge worker (judge/worker.py). Image built from judge/sandbox/Dockerfile.
    judge_image: str = "exampro-sandbox:1"
    # Parallel sandboxes (each up to 1 CPU and ~576 MB, outside the judge service's own
    # cap): keep it small so a busy exam cannot starve the API and the DB (architecture §9).
    judge_concurrency: int = Field(default=2, ge=1, le=4)
    judge_poll_seconds: float = 1.0
    docker_bin: str = "docker"

    @model_validator(mode="after")
    def _check_jwt_secret(self) -> "Settings":
        if not self.jwt_secret:
            # The judge worker never issues or checks tokens.
            if self.app_env not in ("development", "judge"):
                raise ValueError("JWT_SECRET must be set when APP_ENV is not 'development'")
            # Dev only: fixed placeholder so tokens survive uvicorn --reload.
            self.jwt_secret = "dev-only-insecure-jwt-secret-do-not-use-in-production"
        return self

    @model_validator(mode="after")
    def _default_cors_regex(self) -> "Settings":
        if self.cors_origin_regex is None and self.app_env == "development":
            # https://<id>-3000.<region>.devtunnels.ms (VS Code "Ports" tab)
            self.cors_origin_regex = DEV_TUNNEL_ORIGIN_REGEX
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
