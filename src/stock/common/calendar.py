from __future__ import annotations

from datetime import date, datetime


def normalize_trade_date(value: str | int | date | datetime | None = None) -> str:
    if value is None:
        return datetime.now().strftime("%Y%m%d")
    if isinstance(value, datetime):
        return value.strftime("%Y%m%d")
    if isinstance(value, date):
        return value.strftime("%Y%m%d")
    text = str(value).replace("-", "")
    if len(text) != 8:
        raise ValueError(f"invalid trade_date: {value}")
    return text


def yyyymmdd_to_iso(value: str | int | None) -> str | None:
    if value is None:
        return None
    text = normalize_trade_date(value)
    return f"{text[:4]}-{text[4:6]}-{text[6:]}"
