from pydantic import AnyHttpUrl
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    calendar_base_url: AnyHttpUrl = AnyHttpUrl("http://127.0.0.1:9000")
    database_url: str | None = None

    def database_dsn(self) -> str:
        if not self.database_url or not self.database_url.startswith("postgresql+asyncpg://"):
            raise ValueError("Укажи DATABASE_URL с драйвером postgresql+asyncpg в .env")
        return self.database_url
