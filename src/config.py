from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from pydantic import Field
from pydantic_settings import BaseSettings


ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


class Settings(BaseSettings):
    minimax_api_key: str = Field(default="", alias="MINIMAX_API_KEY")
    minimax_model: str = Field(default="MiniMax-M2.7-highspeed", alias="MINIMAX_MODEL")
    minimax_base_url: str = Field(default="https://api.minimax.io/v1", alias="MINIMAX_BASE_URL")

    bot_session_id: str = Field(default="whatsapp-bot", alias="BOT_SESSION_ID")
    bot_phone: str = Field(default="", alias="BOT_PHONE")
    target_jid: str = Field(default="", alias="TARGET_JID")
    target_label: str = Field(default="target contact", alias="TARGET_LABEL")
    style_author_name: str = Field(default="Your Name", alias="STYLE_AUTHOR_NAME")
    style_samples_path: Path = Field(default=ROOT / "data" / "style_samples.txt", alias="STYLE_SAMPLES_PATH")

    db_driver: Literal["sqlite", "mysql"] = Field(default="sqlite", alias="DB_DRIVER")
    sqlite_path: Path = Field(default=ROOT / "data" / "app.sqlite", alias="SQLITE_PATH")

    approval_mode: Literal["dry_run", "approve", "auto"] = Field(
        default="dry_run",
        alias="APPROVAL_MODE",
    )
    checkin_enabled: bool = Field(default=False, alias="CHECKIN_ENABLED")
    checkin_interval_minutes: int = Field(default=30, alias="CHECKIN_INTERVAL_MINUTES")
    checkin_text: str = Field(default="", alias="CHECKIN_TEXT")
    message_poll_seconds: int = Field(default=60, alias="MESSAGE_POLL_SECONDS")
    max_replies_per_hour: int = Field(default=6, alias="MAX_REPLIES_PER_HOUR")

    class Config:
        populate_by_name = True


def get_settings() -> Settings:
    settings = Settings()
    if not settings.sqlite_path.is_absolute():
        settings.sqlite_path = ROOT / settings.sqlite_path
    if not settings.style_samples_path.is_absolute():
        settings.style_samples_path = ROOT / settings.style_samples_path
    return settings
