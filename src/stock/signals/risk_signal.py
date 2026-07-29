from __future__ import annotations


def evaluate_risk(row: dict, quote: dict) -> dict | None:
    pct = float(quote.get("pct_chg") or 0)
    price = float(quote.get("price") or 0)
    invalid = float(row.get("invalid_price") or 0)
    if pct <= -5 or (invalid and price < invalid):
        return {"signal_type": "RISK", "signal_level": "S", "reason": ["跌幅或失效价触发风险提醒"]}
    return None
