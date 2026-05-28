from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_base_url: str | None = None

    whatsapp_access_token: str = ""
    whatsapp_phone_number_id: str = ""
    whatsapp_verify_token: str = "medassist-verify"
    whatsapp_api_version: str = "v21.0"

    doctor_whatsapp_number: str = ""
    database_url: str = "sqlite+aiosqlite:///./medassist.db"

    auto_send_low_priority: bool = False
    urgent_alert_enabled: bool = True
    app_secret_key: str = "dev-secret"


settings = Settings()
