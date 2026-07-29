import numpy as np
import pandas as pd


def score_moneyflow(df: pd.DataFrame) -> pd.Series:
    mf = df.get("net_mf_amount")
    if mf is None:
        return pd.Series(50, index=df.index)
    return pd.Series(np.clip(50 + np.sign(mf.fillna(0)) * 15, 0, 100), index=df.index)
