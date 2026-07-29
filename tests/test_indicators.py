from stock.data_source.base import mock_daily_frame
from stock.factors.factor_engine import add_all_indicators


def test_indicators_added():
    df = add_all_indicators(mock_daily_frame(rows=80))
    for col in ["MA5", "MA20", "MACD", "RSI14", "BOLL_UPPER", "K", "ATR", "volume_ratio"]:
        assert col in df.columns
