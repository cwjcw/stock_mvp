import pandas as pd


def add_boll(df: pd.DataFrame, window: int = 20, n: float = 2.0) -> pd.DataFrame:
    out = df.sort_values(["ts_code", "trade_date"]).copy()
    mid = out.groupby("ts_code")["close"].transform(lambda s: s.rolling(window, min_periods=1).mean())
    std = out.groupby("ts_code")["close"].transform(lambda s: s.rolling(window, min_periods=1).std()).fillna(0)
    out["BOLL_MID"] = mid
    out["BOLL_UPPER"] = mid + n * std
    out["BOLL_LOWER"] = mid - n * std
    return out
