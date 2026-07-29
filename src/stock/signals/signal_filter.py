from __future__ import annotations

from stock.common.config import get_settings
from time import monotonic


_cooldowns: dict[str, float] = {}


class SignalFilter:
    def __init__(self, dry_run: bool = False):
        self.dry_run = dry_run
        self.cooldown = int(get_settings().strategy_yaml.get("signals", {}).get("cooldown_minutes", 30)) * 60

    def allow(self, ts_code: str, signal_type: str) -> bool:
        if self.dry_run:
            return True
        key = f"signal:cooldown:{ts_code}:{signal_type}"
        now = monotonic()
        if _cooldowns.get(key, 0) > now:
            return False
        _cooldowns[key] = now + self.cooldown
        return True
