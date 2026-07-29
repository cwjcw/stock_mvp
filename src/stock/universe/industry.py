import pandas as pd


def industry_summary(df: pd.DataFrame) -> pd.DataFrame:
    if "industry" not in df:
        return pd.DataFrame()
    return df.groupby("industry", dropna=False).agg(count=("ts_code", "count"), avg_score=("total_score", "mean")).reset_index()
