from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # App
    app_name: str = "KDDE Global Matching Platform"
    environment: str = "development"
    allowed_origins: str = "http://localhost:3000"

    # Database
    database_url: str = "postgresql+asyncpg://kdde:kdde_secret@localhost:5432/kdde_db"

    # Security
    secret_key: str = "change_me_in_production"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440  # 24 hours

    # Founder Mode — internal admin dashboard
    # Set ADMIN_SECRET to a strong random string in production.
    # An empty value disables the /admin endpoints entirely.
    admin_secret: str = ""

    # External APIs
    numbeo_api_key: str = ""
    openai_api_key: str = ""

    # SMS / OTP (Twilio or Netgsm)
    sms_provider: str = "twilio"
    sms_provider_key: str = ""
    sms_from_number: str = ""

    # Email / SMTP (for parent reports and consent notifications)
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = "noreply@kdde.ai"

    class Config:
        env_file = ".env"
        extra = "ignore"

    @property
    def origins_list(self) -> list[str]:
        return [o.strip() for o in self.allowed_origins.split(",")]


@lru_cache
def get_settings() -> Settings:
    return Settings()
