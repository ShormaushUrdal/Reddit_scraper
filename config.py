from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    reddit_client_id: str
    reddit_client_secret: str
    reddit_user_agent: str = "reelbot/1.0"
    target_subreddits: list[str] = ["funny"]
    fetch_limit: int = 10

    @field_validator("target_subreddits", mode="before")
    @classmethod
    def parse_subreddits(cls, v):
        if isinstance(v, str):
            return [s.strip() for s in v.split(",") if s.strip()]
        return v


@lru_cache
def get_settings() -> Settings:
    return Settings()
