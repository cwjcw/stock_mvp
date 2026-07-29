from __future__ import annotations


def evaluate_buy(row: dict, quote: dict) -> dict | None:
    price = float(quote.get("price") or quote.get("close") or 0)
    watch = float(row.get("watch_price") or 0)
    if price > watch * 1.002 and float(quote.get("pct_chg") or 0) < 7:
        return {"signal_type": "BUY", "signal_level": "A", "reason": ["价格突破关注价", "当日涨幅未超过7%"]}
    if price >= watch:
        return {"signal_type": "WATCH", "signal_level": "B", "reason": ["价格接近或达到关注价"]}
    return None
