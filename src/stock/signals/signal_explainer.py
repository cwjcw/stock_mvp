from __future__ import annotations


def explain_signal(signal: dict, row: dict, quote: dict) -> str:
    reasons = signal.get("reason") or []
    if isinstance(reasons, str):
        reasons = [reasons]
    extras = [
        f"现价 {quote.get('price')}",
        f"关注价 {row.get('watch_price')}",
        f"止损价 {row.get('stop_loss_price')}",
    ]
    return "；".join([*reasons, *extras])
