from __future__ import annotations

from datetime import datetime

import pandas as pd
from tenacity import retry, stop_after_attempt, wait_exponential

from stock.common.config import get_settings
from stock.common.logger import get_logger
from stock.common.network import no_proxy_env
from stock.data_source.base import BaseDataSource

logger = get_logger(__name__)


class AkShareClient(BaseDataSource):
    def __init__(self, mock: bool | None = None):
        super().__init__(get_settings().mock_mode if mock is None else mock)

    def health(self) -> dict:
        return {"source": "akshare", "mock": self.mock}

    @retry(stop=stop_after_attempt(2), wait=wait_exponential(multiplier=1, min=1, max=4))
    def realtime_all(self) -> pd.DataFrame:
        if self.mock:
            now = datetime.now()
            return pd.DataFrame(
                [
                    {"ts_code": "000001.SZ", "name": "平安银行", "price": 12.5, "pct_chg": 2.1, "volume": 1500000, "amount": 18750000, "datetime": now, "source": "mock"},
                    {"ts_code": "600519.SH", "name": "贵州茅台", "price": 1600.0, "pct_chg": 0.8, "volume": 90000, "amount": 144000000, "datetime": now, "source": "mock"},
                ]
            )
        try:
            raw = self._call_with_proxy_fallback(lambda ak: ak.stock_zh_a_spot_em(), "realtime_all")
            return self.standardize_realtime(raw)
        except Exception as exc:
            logger.warning(f"akshare realtime_all failed: {exc}")
            return pd.DataFrame()

    def realtime_stock(self, ts_code: str) -> dict:
        quote = self.realtime_stock_direct(ts_code)
        if quote:
            return quote
        df = self.realtime_all()
        if df.empty or "ts_code" not in df.columns:
            return {}
        row = df[df["ts_code"] == ts_code]
        return row.iloc[0].to_dict() if not row.empty else {}

    def realtime_stock_direct(self, ts_code: str) -> dict:
        """Fetch one stock quote without downloading the whole A-share market."""
        if self.mock:
            return {}
        symbol = self.to_symbol(ts_code)
        try:
            info = self._safe_item_value_call(
                lambda ak: ak.stock_individual_info_em(symbol=symbol),
                f"stock_individual_info_em {symbol}",
            )
            bid_ask = self._safe_item_value_call(
                lambda ak: ak.stock_bid_ask_em(symbol=symbol),
                f"stock_bid_ask_em {symbol}",
            )
            if not info and not bid_ask:
                return {}
            price = self._to_float(bid_ask.get("最新", info.get("最新")))
            return {
                "ts_code": self.to_ts_code(symbol),
                "name": info.get("股票简称"),
                "price": price,
                "pct_chg": self._to_float(bid_ask.get("涨幅")),
                "volume": self._to_float(bid_ask.get("总手")),
                "amount": self._to_float(bid_ask.get("金额")),
                "datetime": datetime.now(),
                "source": "akshare",
            }
        except Exception as exc:
            logger.warning(f"akshare realtime_stock_direct failed for {ts_code}: {exc}")
            return {}

    def moneyflow(self, trade_date: str | None = None) -> pd.DataFrame:
        if self.mock:
            return pd.DataFrame(
                [
                    {"ts_code": "000001.SZ", "trade_date": trade_date, "net_mf_amount": 10000000, "source": "mock"},
                    {"ts_code": "600519.SH", "trade_date": trade_date, "net_mf_amount": 5000000, "source": "mock"},
                ]
            )
        try:
            raw = self._call_with_proxy_fallback(
                lambda ak: ak.stock_individual_fund_flow_rank(indicator="今日"),
                "stock_individual_fund_flow_rank",
            )
            return raw
        except Exception as exc:
            logger.warning(f"akshare moneyflow failed: {exc}")
            return pd.DataFrame()

    def news(self, ts_code: str | None = None) -> pd.DataFrame:
        if self.mock:
            return pd.DataFrame([{"ts_code": ts_code or "000001.SZ", "title": "mock news", "datetime": datetime.now(), "source": "mock"}])
        try:
            symbol = self.to_symbol(ts_code or "000001")
            return self._call_with_proxy_fallback(lambda ak: ak.stock_news_em(symbol=symbol), f"stock_news_em {symbol}")
        except Exception as exc:
            logger.warning(f"akshare news failed: {exc}")
            return pd.DataFrame()

    def sectors(self) -> pd.DataFrame:
        if self.mock:
            return pd.DataFrame([{"name": "银行", "pct_chg": 1.2, "source": "mock"}])
        try:
            return self._call_with_proxy_fallback(lambda ak: ak.stock_board_industry_name_em(), "sectors")
        except Exception as exc:
            logger.warning(f"akshare sectors failed: {exc}")
            return pd.DataFrame()

    @staticmethod
    def standardize_realtime(raw: pd.DataFrame) -> pd.DataFrame:
        if raw.empty:
            return pd.DataFrame()
        df = raw.rename(
            columns={
                "代码": "symbol",
                "名称": "name",
                "最新价": "price",
                "涨跌幅": "pct_chg",
                "成交量": "volume",
                "成交额": "amount",
            }
        ).copy()
        df["symbol"] = df["symbol"].astype(str).str.zfill(6)
        df["ts_code"] = df["symbol"].map(AkShareClient.to_ts_code)
        df["datetime"] = datetime.now()
        df["source"] = "akshare"
        return df[["ts_code", "name", "price", "pct_chg", "volume", "amount", "datetime", "source"]]

    @staticmethod
    def to_symbol(ts_code: str) -> str:
        return str(ts_code).split(".")[0].zfill(6)

    @staticmethod
    def to_ts_code(symbol: str) -> str:
        code = str(symbol).split(".")[0].zfill(6)
        if code.startswith(("4", "8", "9")):
            suffix = ".BJ"
        elif code.startswith("6"):
            suffix = ".SH"
        else:
            suffix = ".SZ"
        return f"{code}{suffix}"

    @staticmethod
    def _item_value_frame_to_dict(df: pd.DataFrame) -> dict:
        if df.empty or not {"item", "value"}.issubset(df.columns):
            return {}
        return dict(zip(df["item"], df["value"], strict=False))

    @staticmethod
    def _to_float(value) -> float | None:
        if value is None:
            return None
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _call_with_proxy_fallback(operation, label: str):
        try:
            with no_proxy_env():
                import akshare as ak

                return operation(ak)
        except Exception as no_proxy_exc:
            try:
                import akshare as ak

                return operation(ak)
            except Exception as proxy_exc:
                logger.debug(f"akshare {label} failed without proxy: {no_proxy_exc}")
                raise proxy_exc

    @classmethod
    def _safe_item_value_call(cls, operation, label: str) -> dict:
        try:
            return cls._item_value_frame_to_dict(cls._call_with_proxy_fallback(operation, label))
        except Exception as exc:
            logger.debug(f"akshare {label} failed: {exc}")
            return {}
