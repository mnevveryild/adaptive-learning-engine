from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.paths import ENV_FILE


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        # İleride başka araçlar için de değişkenler olabilir, hata vermemesi için ignore dedik
        extra="ignore",
    )

    openai_api_key: SecretStr
    openai_model: str
    # Optional: only Day 3 and Day 4 need it.
    tavily_api_key: SecretStr | None = None
