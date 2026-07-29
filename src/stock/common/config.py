from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv
from pydantic import Field
from pydantic_settings import BaseSettings

PROJECT_ROOT = Path(__file__).resolve().parents[3]


def load_yaml(path: str | Path) -> dict[str, Any]:
    file_path = Path(path)
    if not file_path.is_absolute():
        file_path = PROJECT_ROOT / file_path
    if not file_path.exists():
        return {}
    with file_path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


class Settings(BaseSettings):
    app_env: str = "dev"
    mock_mode: bool = True
    dry_run: bool = True

    tushare_token: str = ""
    wechat_webhook: str = ""
    server_chan_send_key: str = ""
    feishu_webhook: str = ""
    qmt_windows_host: str = "127.0.0.1"
    qmt_windows_port: int = 18080
    ubuntu_api_base_url: str = "http://127.0.0.1:8000"

    settings_yaml: dict[str, Any] = Field(default_factory=dict)
    strategy_yaml: dict[str, Any] = Field(default_factory=dict)
    universe_yaml: dict[str, Any] = Field(default_factory=dict)
    logging_yaml: dict[str, Any] = Field(default_factory=dict)

    @property
    def raw_path(self) -> Path:
        return PROJECT_ROOT / self.settings_yaml.get("paths", {}).get("raw", "data/raw")

    @property
    def warehouse_path(self) -> Path:
        return PROJECT_ROOT / self.settings_yaml.get("paths", {}).get("warehouse", "data/warehouse")

    @property
    def cache_path(self) -> Path:
        return PROJECT_ROOT / self.settings_yaml.get("paths", {}).get("cache", "data/cache")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    env_file = PROJECT_ROOT / ".env"
    example_file = PROJECT_ROOT / ".env.example"
    if env_file.exists():
        load_dotenv(env_file)
    elif example_file.exists():
        load_dotenv(example_file)

    settings = Settings(
        settings_yaml=load_yaml("config/settings.yaml"),
        strategy_yaml=load_yaml("config/strategy.yaml"),
        universe_yaml=load_yaml("config/universe.yaml"),
        logging_yaml=load_yaml("config/logging.yaml"),
    )

    # Environment variables win over YAML toggles.
    settings.mock_mode = os.getenv(
        "MOCK_MODE", str(settings.settings_yaml.get("app", {}).get("mock_mode", settings.mock_mode))
    ).lower() in {"1", "true", "yes", "y"}
    settings.dry_run = os.getenv(
        "DRY_RUN", str(settings.settings_yaml.get("app", {}).get("dry_run", settings.dry_run))
    ).lower() in {"1", "true", "yes", "y"}
    return settings
