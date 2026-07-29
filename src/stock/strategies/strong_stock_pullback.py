import pandas as pd

from stock.strategies.base import BaseStrategy


class StrongStockPullbackStrategy(BaseStrategy):
    name = "strong_stock_pullback"

    def select(self, df: pd.DataFrame) -> pd.DataFrame:
        mask = (df["ret_60d"] > 15) & (df["close"] > df["MA60"]) & (df["close"].between(df["MA30"] * 0.97, df["MA20"] * 1.03)) & (df["MACD"] > -0.2)
        out = df[mask].copy()
        out["strategy_tag"] = self.name
        out["strategy_reason"] = "强势股回踩：中期强势，价格靠近均线，MACD未明显走坏"
        return out
