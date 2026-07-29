import pandas as pd

from stock.strategies.base import BaseStrategy


class TrendBreakoutStrategy(BaseStrategy):
    name = "trend_breakout"

    def select(self, df: pd.DataFrame) -> pd.DataFrame:
        mask = (
            (df["close"] > df["MA20"])
            & (df["MA20"] > df["MA60"])
            & (df["ret_20d"] > 10)
            & (df["VOL_MA5"] > df["VOL_MA20"] * 1.3)
            & (df["is_near_20d_high"])
        )
        out = df[mask].copy()
        out["strategy_tag"] = self.name
        out["strategy_reason"] = "趋势突破：站上MA20，MA20高于MA60，20日涨幅和量能满足条件"
        return out
