import numpy as np
import pandas as pd


def score_fundamental(df: pd.DataFrame) -> pd.Series:
    pe = df.get("pe_ttm")
    if pe is None:
        return pd.Series(50, index=df.index)
    score = 70 - np.clip((pe.fillna(30) - 20) * 0.8, -20, 40)
    return pd.Series(np.clip(score, 0, 100), index=df.index)
