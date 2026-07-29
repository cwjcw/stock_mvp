from __future__ import annotations


def evaluate_sell(row: dict, quote: dict) -> dict | None:
    price = float(quote.get("price") or 0)
    stop = float(row.get("stop_loss_price") or 0)
    if stop and price < stop:
        return {"signal_type": "SELL", "signal_level": "A", "reason": ["价格跌破止损价"]}
    return None
