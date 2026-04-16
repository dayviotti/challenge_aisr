from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import model_validator
from typing import Literal


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    LLM_PROVIDER: Literal["OPENAI", "OLLAMA"]
    OPENAI_API_KEY: str = ""
    OLLAMA_ENDPOINT: str = ""

    DATABASE_URL: str = "sqlite:////app/data/app.db"

    @model_validator(mode="after")
    def check_provider_credentials(self) -> "Settings":
        if self.LLM_PROVIDER == "OPENAI" and not self.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is required when LLM_PROVIDER=OPENAI")
        if self.LLM_PROVIDER == "OLLAMA" and not self.OLLAMA_ENDPOINT:
            raise ValueError("OLLAMA_ENDPOINT is required when LLM_PROVIDER=OLLAMA")
        return self


settings = Settings()
