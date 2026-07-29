import numpy as np
import pandas as pd


def score_momentum(df: pd.DataFrame) -> pd.Series:
    r5 = df.get("ret_5d", 0).fillna(0)
    r20 = df.get("ret_20d", 0).fillna(0)
    macd = df.get("MACD", 0).fillna(0)
    score = 50 + np.clip(r5, -10, 10) * 2 + np.clip(r20, -20, 20) + np.where(macd > 0, 10, -5)
    return pd.Series(np.clip(score, 0, 100), index=df.index)
