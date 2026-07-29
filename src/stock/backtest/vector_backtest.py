import pandas as pd

from stock.backtest.performance import calc_performance


def backtest_selected_pool(kline: pd.DataFrame, selected: pd.DataFrame, hold_days: int = 5) -> dict:
    merged = selected[["ts_code", "trade_date"]].merge(kline, on=["ts_code", "trade_date"], how="left")
    merged["exit_close"] = merged.groupby("ts_code")["close"].shift(-hold_days)
    merged["ret"] = merged["exit_close"] / merged["close"] - 1
    equity = (1 + merged["ret"].fillna(0)).cumprod()
    return {"trades": merged, "performance": calc_performance(equity if not equity.empty else pd.Series([1.0]))}
