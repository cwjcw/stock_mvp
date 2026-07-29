from stock.data_source.base import mock_daily_frame
from stock.factors.factor_engine import calculate_factors


def test_factor_scores():
    df = calculate_factors(mock_daily_frame(rows=100))
    assert "total_score" in df.columns
    assert df["trend_score"].between(0, 100).all()
