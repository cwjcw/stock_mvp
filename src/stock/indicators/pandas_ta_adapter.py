import pandas as pd


def try_add_pandas_ta(df: pd.DataFrame) -> pd.DataFrame:
    try:
        import pandas_ta as ta  # noqa: F401
    except Exception:
        return df
    return df
