from __future__ import annotations

from datetime import datetime


def standardize_tick(ts_code: str, tick: dict | None) -> dict:
    tick = tick or {}
    price = tick.get("lastPrice") or tick.get("price") or tick.get("last_price") or tick.get("close")
    pre_close = tick.get("lastClose") or tick.get("preClose") or tick.get("pre_close")
    pct_chg = None
    try:
        if price is not None and pre_close:
            pct_chg = (float(price) / float(pre_close) - 1) * 100
    except Exception:
        pct_chg = None
    return {
        "ts_code": ts_code,
        "datetime": datetime.now().isoformat(),
        "open": tick.get("open"),
        "high": tick.get("high"),
        "low": tick.get("low"),
        "close": tick.get("close"),
        "pre_close": pre_close,
        "price": price,
        "volume": tick.get("volume") or tick.get("vol"),
        "amount": tick.get("amount"),
        "pct_chg": pct_chg,
        "source": "qmt",
        "raw": tick,
    }


class QmtSubscriber:
    def __init__(self, mock_qmt: bool = True):
        self.mock_qmt = mock_qmt
        self.codes: set[str] = set()

    def subscribe(self, codes: list[str]) -> dict:
        clean_codes = [code.strip().upper() for code in codes if code and code.strip()]
        self.codes.update(clean_codes)
        if not self.mock_qmt:
            try:
                from xtquant import xtdata

                for code in clean_codes:
                    xtdata.subscribe_quote(code, period="tick", count=-1)
            except Exception as exc:
                return {"subscribed": sorted(self.codes), "warning": f"xtquant subscribe failed: {exc}"}
        return {"subscribed": sorted(self.codes)}

    def unsubscribe(self, codes: list[str]) -> dict:
        clean_codes = [code.strip().upper() for code in codes if code and code.strip()]
        for code in clean_codes:
            self.codes.discard(code)
        if not self.mock_qmt:
            try:
                from xtquant import xtdata

                for code in clean_codes:
                    xtdata.unsubscribe_quote(code, period="tick")
            except Exception as exc:
                return {"subscribed": sorted(self.codes), "warning": f"xtquant unsubscribe failed: {exc}"}
        return {"subscribed": sorted(self.codes)}

    def realtime(self, codes: list[str] | None = None) -> list[dict]:
        use_codes = [code.strip().upper() for code in (codes or sorted(self.codes) or ["000001.SZ"]) if code]
        if self.mock_qmt:
            return [
                {"ts_code": code, "price": 12.8, "pct_chg": 2.2, "volume": 1000000, "amount": 12800000, "datetime": datetime.now().isoformat(), "source": "mock_qmt"}
                for code in use_codes
            ]
        try:
            from xtquant import xtdata

            result = []
            ticks = xtdata.get_full_tick(use_codes)
            for code in use_codes:
                result.append(standardize_tick(code, ticks.get(code)))
            return result
        except Exception as exc:
            return [{"error": f"xtquant realtime failed: {exc}", "source": "qmt"}]
