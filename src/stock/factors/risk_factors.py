import numpy as np
import pandas as pd


def score_risk(df: pd.DataFrame) -> pd.Series:
    amp = df.get("amplitude", 0).fillna(0)
    r5 = df.get("ret_5d", 0).fillna(0)
    score = 20 + np.clip(amp * 4, 0, 40) + np.where(r5 < -8, 25, 0)
    return pd.Series(np.clip(score, 0, 100), index=df.index)
