from __future__ import annotations

import pandas as pd
from tenacity import retry, stop_after_attempt, wait_exponential

from stock.common.config import get_settings
from stock.common.constants import STANDARD_QUOTE_COLUMNS
from stock.common.logger import get_logger
from stock.common.network import no_proxy_env
from stock.data_source.base import BaseDataSource, mock_daily_frame

logger = get_logger(__name__)


class TushareClient(BaseDataSource):
    def __init__(self, token: str | None = None, mock: bool | None = None):
        settings = get_settings()
        super().__init__(settings.mock_mode if mock is None else mock)
        self.token = token if token is not None else settings.tushare_token
        self._pro = None

    @property
    def pro(self):
        if self.mock:
            return None
        if self._pro is None:
            with no_proxy_env():
                import tushare as ts

                ts.set_token(self.token)
                self._pro = ts.pro_api(self.token)
        return self._pro

    def health(self) -> dict:
        return {"source": "tushare", "mock": self.mock, "configured": bool(self.token)}

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
    def stock_basic(self) -> pd.DataFrame:
        if self.mock:
            return pd.DataFrame(
                [
                    {
                        "ts_code": "000001.SZ",
                        "symbol": "000001",
                        "name": "平安银行",
                        "area": "深圳",
                        "industry": "银行",
                        "market": "主板",
                        "list_date": "19910403",
                        "is_hs": "S",
                    },
                    {
                        "ts_code": "600519.SH",
                        "symbol": "600519",
                        "name": "贵州茅台",
                        "area": "贵州",
                        "industry": "白酒",
                        "market": "主板",
                        "list_date": "20010827",
                        "is_hs": "H",
                    },
                ]
            )
        with no_proxy_env():
            return self.pro.stock_basic(
                exchange="", list_status="L", fields="ts_code,symbol,name,area,industry,market,list_date,is_hs"
            )

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
    def trade_calendar(self, start_date: str = "20240101", end_date: str = "20261231") -> pd.DataFrame:
        if self.mock:
            dates = pd.bdate_range(start=start_date, end=end_date).strftime("%Y%m%d")
            return pd.DataFrame(
                {"exchange": "SSE", "cal_date": dates, "is_open": True, "pretrade_date": pd.Series(dates).shift(1)}
            )
        with no_proxy_env():
            df = self.pro.trade_cal(exchange="SSE", start_date=start_date, end_date=end_date)
        df["is_open"] = df["is_open"].astype(bool)
        return df[["exchange", "cal_date", "is_open", "pretrade_date"]]

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
    def daily(self, trade_date: str | None = None, ts_code: str | None = None, start_date: str | None = None, end_date: str | None = None) -> pd.DataFrame:
        if self.mock:
            codes = [ts_code] if ts_code else ["000001.SZ", "600519.SH"]
            frames = [mock_daily_frame(code, trade_date or end_date or "20260522", rows=140) for code in codes]
            df = pd.concat(frames, ignore_index=True)
            if trade_date:
                df = df[df["trade_date"] == trade_date]
            return df[STANDARD_QUOTE_COLUMNS]
        with no_proxy_env():
            df = self.pro.daily(ts_code=ts_code or "", trade_date=trade_date, start_date=start_date, end_date=end_date)
        return self.standardize_daily(df)

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
    def adj_factor(self, trade_date: str | None = None, ts_code: str | None = None, start_date: str | None = None, end_date: str | None = None) -> pd.DataFrame:
        if self.mock:
            df = self.daily(trade_date=trade_date, ts_code=ts_code, start_date=start_date, end_date=end_date)
            return df[["ts_code", "trade_date"]].assign(adj_factor=1.0, source="mock")
        with no_proxy_env():
            return self.pro.adj_factor(ts_code=ts_code or "", trade_date=trade_date, start_date=start_date, end_date=end_date)

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
    def daily_basic(self, trade_date: str | None = None, ts_code: str | None = None, start_date: str | None = None, end_date: str | None = None) -> pd.DataFrame:
        if self.mock:
            df = self.daily(trade_date=trade_date, ts_code=ts_code, start_date=start_date, end_date=end_date)
            return df[["ts_code", "trade_date", "turnover_rate"]].assign(pe_ttm=15.0, pb=1.2, total_mv=1000000.0, source="mock")
        with no_proxy_env():
            return self.pro.daily_basic(ts_code=ts_code or "", trade_date=trade_date, start_date=start_date, end_date=end_date)

    @retry(stop=stop_after_attempt(2), wait=wait_exponential(multiplier=1, min=1, max=4))
    def news(self, start_datetime: str | None = None, end_datetime: str | None = None, src: str = "sina") -> pd.DataFrame:
        if self.mock:
            return pd.DataFrame(
                [
                    {
                        "datetime": start_datetime or "2026-05-22 09:30:00",
                        "title": "mock Tushare 新闻快讯",
                        "content": "这是一条 mock 新闻，用于验证资讯同步链路。",
                        "src": src,
                        "url": "",
                        "source": "tushare",
                        "api": "news",
                    }
                ]
            )
        try:
            with no_proxy_env():
                df = self.pro.news(src=src, start_date=start_datetime, end_date=end_datetime)
            return self.standardize_news(df, api="news", src=src)
        except Exception as exc:
            logger.warning(f"tushare news failed: {exc}")
            return pd.DataFrame()

    @retry(stop=stop_after_attempt(2), wait=wait_exponential(multiplier=1, min=1, max=4))
    def major_news(self, start_datetime: str | None = None, end_datetime: str | None = None, src: str = "") -> pd.DataFrame:
        if self.mock:
            return pd.DataFrame(
                [
                    {
                        "datetime": start_datetime or "2026-05-22 10:00:00",
                        "title": "mock Tushare 长篇新闻",
                        "content": "这是一条 mock 长篇通讯，用于验证 major_news。",
                        "src": src or "mock",
                        "url": "",
                        "source": "tushare",
                        "api": "major_news",
                    }
                ]
            )
        try:
            with no_proxy_env():
                df = self.pro.major_news(src=src, start_date=start_datetime, end_date=end_datetime)
            return self.standardize_news(df, api="major_news", src=src)
        except Exception as exc:
            logger.warning(f"tushare major_news failed: {exc}")
            return pd.DataFrame()

    @retry(stop=stop_after_attempt(2), wait=wait_exponential(multiplier=1, min=1, max=4))
    def announcements(
        self,
        ann_date: str | None = None,
        ts_code: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> pd.DataFrame:
        if self.mock:
            return pd.DataFrame(
                [
                    {
                        "ts_code": ts_code or "000001.SZ",
                        "ann_date": ann_date or start_date or "20260522",
                        "title": "mock 上市公司公告",
                        "url": "",
                        "rec_time": "2026-05-22 18:00:00",
                        "source": "tushare",
                        "api": "anns_d",
                    }
                ]
            )
        try:
            with no_proxy_env():
                df = self.pro.anns_d(
                    ts_code=ts_code or "",
                    ann_date=ann_date,
                    start_date=start_date,
                    end_date=end_date,
                )
            return self.standardize_announcements(df)
        except Exception as exc:
            logger.warning(f"tushare anns_d failed: {exc}")
            return pd.DataFrame()

    @staticmethod
    def standardize_daily(df: pd.DataFrame) -> pd.DataFrame:
        if df.empty:
            return pd.DataFrame(columns=STANDARD_QUOTE_COLUMNS)
        out = df.copy()
        out["datetime"] = pd.to_datetime(out["trade_date"])
        out["price"] = out["close"]
        out["volume"] = out.get("vol", out.get("volume", 0))
        out["source"] = "tushare"
        if "turnover_rate" not in out.columns:
            out["turnover_rate"] = None
        return out.reindex(columns=STANDARD_QUOTE_COLUMNS)

    @staticmethod
    def standardize_news(df: pd.DataFrame, api: str, src: str = "") -> pd.DataFrame:
        if df.empty:
            return pd.DataFrame(columns=["datetime", "title", "content", "src", "url", "source", "api"])
        out = df.copy()
        if "datetime" not in out.columns and "pub_time" in out.columns:
            out["datetime"] = out["pub_time"]
        if "content" not in out.columns:
            out["content"] = out.get("summary", "")
        if "src" not in out.columns:
            out["src"] = src
        if "url" not in out.columns:
            out["url"] = ""
        out["source"] = "tushare"
        out["api"] = api
        return out

    @staticmethod
    def standardize_announcements(df: pd.DataFrame) -> pd.DataFrame:
        if df.empty:
            return pd.DataFrame(columns=["ts_code", "ann_date", "title", "url", "rec_time", "source", "api"])
        out = df.copy()
        if "url" not in out.columns:
            out["url"] = ""
        if "rec_time" not in out.columns:
            out["rec_time"] = None
        out["source"] = "tushare"
        out["api"] = "anns_d"
        return out
