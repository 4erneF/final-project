from pydantic import AnyHttpUrl
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    calendar_base_url: AnyHttpUrl = AnyHttpUrl("http://127.0.0.1:9000")
