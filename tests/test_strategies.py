from stock.data_source.base import mock_daily_frame
from stock.factors.factor_engine import calculate_factors
from stock.strategies.multi_factor_score import MultiFactorScoreStrategy


def test_multi_factor_strategy_runs():
    df = calculate_factors(mock_daily_frame(rows=140))
    latest = df[df["trade_date"] == df["trade_date"].max()]
    selected = MultiFactorScoreStrategy().select(latest)
    assert "strategy_tag" in selected.columns
