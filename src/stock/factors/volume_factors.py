import numpy as np
import pandas as pd


def score_volume(df: pd.DataFrame) -> pd.Series:
    ratio = df.get("volume_ratio", 1).fillna(1)
    score = 45 + np.clip((ratio - 1) * 35, -20, 35)
    score += np.where(df.get("VOL_MA5", 0) > df.get("VOL_MA20", 0), 15, 0)
    return pd.Series(np.clip(score, 0, 100), index=df.index)
