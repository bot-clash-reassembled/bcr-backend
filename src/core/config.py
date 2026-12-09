from pydantic import PostgresDsn
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", env_prefix="BCR_", env_parse_none_str=""
    )

    app_name: str = "BCR API"
    battle_max_turns: int = 25
    database_url: PostgresDsn
    debug: bool = False
    github_app_client_id: str
    github_app_client_secret: str
    global_default_league_id: int | None = None
    jwt_secret_key: str
    league_match_hour_utc: int = 9
    new_registrations_allowed: bool = True
    telegram_bot_id: str
    web_root_url: str


settings = Settings()
