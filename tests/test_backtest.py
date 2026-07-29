import pandas as pd

from stock.backtest.performance import calc_performance


def test_performance():
    perf = calc_performance(pd.Series([1.0, 1.1, 1.05]))
    assert "max_drawdown" in perf
