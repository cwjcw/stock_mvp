import numpy as np
import pandas as pd


def score_trend(df: pd.DataFrame) -> pd.Series:
    score = np.where(df.get("is_ma_bullish", False), 35, 10)
    score += np.where(df["close"] > df.get("MA20", df["close"]), 25, 0)
    score += np.where(df.get("is_near_20d_high", False), 25, 0)
    score += np.clip(df.get("ret_20d", 0).fillna(0), -20, 20) * 0.75
    return pd.Series(np.clip(score, 0, 100), index=df.index)
