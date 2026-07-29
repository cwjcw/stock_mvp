from __future__ import annotations

from abc import ABC, abstractmethod

import pandas as pd


class BaseDataSource(ABC):
    def __init__(self, mock: bool = False):
        self.mock = mock

    @abstractmethod
    def health(self) -> dict:
        raise NotImplementedError


def mock_daily_frame(ts_code: str = "000001.SZ", trade_date: str = "20260522", rows: int = 120) -> pd.DataFrame:
    dates = pd.bdate_range(end=pd.to_datetime(trade_date), periods=rows).strftime("%Y%m%d")
    base = pd.Series(range(rows), dtype="float64")
    close = 10 + base * 0.03 + (base % 7) * 0.04
    df = pd.DataFrame(
        {
            "ts_code": ts_code,
            "trade_date": dates,
            "datetime": pd.to_datetime(dates),
            "open": close * 0.99,
            "high": close * 1.03,
            "low": close * 0.97,
            "close": close,
            "pre_close": close.shift(1).fillna(close.iloc[0]),
            "price": close,
            "volume": 1000000 + base * 10000,
            "amount": (1000000 + base * 10000) * close,
            "turnover_rate": 1.2 + (base % 10) * 0.1,
            "pct_chg": close.pct_change().fillna(0) * 100,
            "source": "mock",
        }
    )
    return df
