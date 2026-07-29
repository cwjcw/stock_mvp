import pandas as pd

from stock.strategies.base import BaseStrategy


class LowPositionReversalStrategy(BaseStrategy):
    name = "low_position_reversal"

    def select(self, df: pd.DataFrame) -> pd.DataFrame:
        mask = (df["ret_60d"] < -10) & (df["MACD_DIF"] >= df["MACD_DEA"] * 0.98) & (df["volume_ratio"] > 1.0) & (df["close"] > df["MA20"])
        out = df[mask].copy()
        out["strategy_tag"] = self.name
        out["strategy_reason"] = "低位反转：前期跌幅较大，MACD改善，温和放量并站上MA20"
        return out
