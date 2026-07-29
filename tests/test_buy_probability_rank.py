from stock.data_source.base import mock_daily_frame
from stock.signals.buy_probability_rank import append_realtime_snapshot, filter_universe, rank_latest_buy_probability


def test_rank_latest_buy_probability_outputs_probability_and_decision():
    df = mock_daily_frame("000001.SZ", "20260522", rows=90)

    ranked = rank_latest_buy_probability(df)

    assert len(ranked) == 1
    assert ranked.loc[0, "ts_code"] == "000001.SZ"
    assert ranked.loc[0, "buy_probability"] >= 5
    assert ranked.loc[0, "buy_probability"] <= 95
    assert ranked.loc[0, "decision"] in {"买入/加仓", "观察/小仓", "不买"}
    assert ranked.loc[0, "reason"]
    for col in ["ret_5d", "ret_20d", "volatility_20d", "drawdown_20d", "breakout_20d", "amount_zscore_20d"]:
        assert col in ranked.columns


def test_append_realtime_snapshot_replaces_same_trade_date():
    history = mock_daily_frame("000001.SZ", "20260522", rows=3)
    realtime = history.tail(1).copy()
    realtime["close"] = 99.0
    realtime["source"] = "akshare_realtime"

    merged = append_realtime_snapshot(history, realtime)

    assert len(merged) == len(history)
    latest = merged.sort_values("trade_date").tail(1).iloc[0]
    assert latest["close"] == 99.0
    assert latest["source"] == "akshare_realtime"


def test_rank_keeps_partial_and_projected_realtime_amount():
    history = mock_daily_frame("000001.SZ", "20260522", rows=30)
    realtime = history.tail(1).copy()
    realtime["trade_date"] = "20260525"
    realtime["source"] = "akshare_realtime"
    realtime["amount_partial"] = 100.0
    realtime["volume_partial"] = 10.0
    realtime["realtime_progress_ratio"] = 0.2
    realtime["is_realtime_partial"] = True
    realtime["amount"] = 500.0
    realtime["volume"] = 50.0
    merged = append_realtime_snapshot(history, realtime)

    ranked = rank_latest_buy_probability(merged)

    assert ranked.loc[0, "trade_date"] == "20260525"
    assert ranked.loc[0, "amount"] == 500.0
    assert ranked.loc[0, "amount_partial"] == 100.0
    assert ranked.loc[0, "is_realtime_partial"]


def test_filter_universe_excludes_st_and_star_market_by_default():
    import pandas as pd

    stock_basic = pd.DataFrame(
        [
            {"ts_code": "000001.SZ", "name": "平安银行", "market": "主板"},
            {"ts_code": "000002.SZ", "name": "*ST测试", "market": "主板"},
            {"ts_code": "688001.SH", "name": "科创测试", "market": "科创板"},
        ]
    )

    filtered = filter_universe(stock_basic)

    assert filtered["ts_code"].tolist() == ["000001.SZ"]
