from __future__ import annotations

import sys
from pathlib import Path

from loguru import logger

from stock.common.config import PROJECT_ROOT, get_settings

_CONFIGURED = False


def setup_logger(name: str = "stock", log_file: str | None = None):
    global _CONFIGURED
    settings = get_settings()
    cfg = settings.logging_yaml
    if not _CONFIGURED:
        logger.remove()
        logger.add(
            sys.stdout,
            level=cfg.get("level", "INFO"),
            format=cfg.get("format"),
            enqueue=True,
        )
        _CONFIGURED = True

    if log_file:
        path = Path(log_file)
        if not path.is_absolute():
            path = PROJECT_ROOT / path
        path.parent.mkdir(parents=True, exist_ok=True)
        logger.add(
            path,
            level=cfg.get("level", "INFO"),
            rotation=cfg.get("rotation", "20 MB"),
            retention=cfg.get("retention", "30 days"),
            format=cfg.get("format"),
            enqueue=True,
        )
    return logger.bind(module=name)


def get_logger(name: str = "stock"):
    return setup_logger(name)
