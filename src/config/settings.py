"""Application settings (pattern aligned with Backend_AI_V1)."""

from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_ENV_FILE = _PROJECT_ROOT / ".env"
load_dotenv(_ENV_FILE)


def _env_file_config() -> dict:
    return {
        "env_file": str(_ENV_FILE),
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


class SnowflakeSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SNOWFLAKE_", **_env_file_config())

    USER: str = ""
    PASSWORD: str = ""
    ACCOUNT: str = ""
    WAREHOUSE: str = ""
    DATABASE: str = ""
    SCHEMA: str = ""


class LLMSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LLM_", **_env_file_config())

    API_KEY: str = ""
    BASE_URL: str = "https://chat.int.bayer.com/api/v2"
    MODEL: str = "gpt-5.4"
    MODEL_FAST: str = "gpt-5.4"
    TEMPERATURE: float = 0.0001
    TIMEOUT: int = 120
    MAX_RETRIES: int = 5


class MonitorSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="MONITOR_", **_env_file_config())

    POLL_INTERVAL_SEC: int = 30
    LOOKBACK_HOURS: int = 24
    STATE_DIR: str = "./state"
    SIMULATION_MODE: bool = False
    HEAL_MAX_RETRIES: int = 3


class NotifySettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="NOTIFY_", **_env_file_config())

    WEBHOOK_URL: str = ""
    EMAIL_TO: str = ""


class ApprovalSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="APPROVAL_", **_env_file_config())

    MODE: str = "cli"
    TIMEOUT_SEC: int = 3600


class AppSettings:
    def __init__(self) -> None:
        self._snowflake: SnowflakeSettings | None = None
        self._llm: LLMSettings | None = None
        self._monitor: MonitorSettings | None = None
        self._notify: NotifySettings | None = None
        self._approval: ApprovalSettings | None = None

    @property
    def snowflake(self) -> SnowflakeSettings:
        if self._snowflake is None:
            self._snowflake = SnowflakeSettings()
        return self._snowflake

    @property
    def llm(self) -> LLMSettings:
        if self._llm is None:
            self._llm = LLMSettings()
        return self._llm

    @property
    def monitor(self) -> MonitorSettings:
        if self._monitor is None:
            self._monitor = MonitorSettings()
        return self._monitor

    @property
    def notify(self) -> NotifySettings:
        if self._notify is None:
            self._notify = NotifySettings()
        return self._notify

    @property
    def approval(self) -> ApprovalSettings:
        if self._approval is None:
            self._approval = ApprovalSettings()
        return self._approval

    @property
    def project_root(self) -> Path:
        return _PROJECT_ROOT

    @property
    def configs_dir(self) -> Path:
        return _PROJECT_ROOT / "configs"

    @property
    def state_dir(self) -> Path:
        p = Path(self.monitor.STATE_DIR)
        if not p.is_absolute():
            p = _PROJECT_ROOT / p
        p.mkdir(parents=True, exist_ok=True)
        return p


@lru_cache
def get_settings() -> AppSettings:
    return AppSettings()


settings = get_settings()
