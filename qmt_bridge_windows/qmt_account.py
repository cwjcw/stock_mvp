from __future__ import annotations


class QmtAccount:
    def __init__(self, mock_qmt: bool = True):
        self.mock_qmt = mock_qmt

    def account(self) -> dict:
        if self.mock_qmt:
            return {"account_id": "mock", "cash": 100000.0, "status": "mock"}
        try:
            from xtquant import xttrader  # noqa: F401
        except Exception as exc:
            return {"error": f"xtquant unavailable: {exc}"}
        return {"status": "connected"}

    def positions(self) -> list[dict]:
        if self.mock_qmt:
            return [{"ts_code": "000001.SZ", "name": "平安银行", "quantity": 1000, "available_quantity": 1000, "cost_price": 12.0}]
        return []
