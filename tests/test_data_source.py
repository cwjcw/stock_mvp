import sys
import types

import pandas as pd

from stock.data_source.akshare_client import AkShareClient
from stock.data_source.tushare_client import TushareClient


def test_tushare_mock_daily():
    df = TushareClient(mock=True).daily(ts_code="000001.SZ", start_date="20240101", end_date="20260522")
    assert not df.empty
    assert {"ts_code", "trade_date", "close", "source"}.issubset(df.columns)


def test_akshare_mock_realtime():
    quote = AkShareClient(mock=True).realtime_stock("000001.SZ")
    assert quote["ts_code"] == "000001.SZ"


def test_akshare_realtime_stock_direct_fallback(monkeypatch):
    fake_ak = types.SimpleNamespace(
        stock_individual_info_em=lambda symbol: pd.DataFrame(
            [
                {"item": "最新", "value": 81.0},
                {"item": "股票代码", "value": symbol},
                {"item": "股票简称", "value": "斯迪克"},
            ]
        ),
        stock_bid_ask_em=lambda symbol: pd.DataFrame(
            [
                {"item": "最新", "value": 81.07},
                {"item": "涨幅", "value": -4.79},
                {"item": "总手", "value": 150703},
                {"item": "金额", "value": 1251021000},
            ]
        ),
    )
    monkeypatch.setitem(sys.modules, "akshare", fake_ak)

    quote = AkShareClient(mock=False).realtime_stock_direct("300806.SZ")

    assert quote["ts_code"] == "300806.SZ"
    assert quote["name"] == "斯迪克"
    assert quote["price"] == 81.07
    assert quote["pct_chg"] == -4.79


def test_akshare_to_ts_code_supports_bj_market():
    assert AkShareClient.to_ts_code("600000") == "600000.SH"
    assert AkShareClient.to_ts_code("300806") == "300806.SZ"
    assert AkShareClient.to_ts_code("835185") == "835185.BJ"
