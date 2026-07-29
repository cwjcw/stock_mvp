import pandas as pd


def add_kdj(df: pd.DataFrame, window: int = 9) -> pd.DataFrame:
    out = df.sort_values(["ts_code", "trade_date"]).copy()
    low_n = out.groupby("ts_code")["low"].transform(lambda s: s.rolling(window, min_periods=1).min())
    high_n = out.groupby("ts_code")["high"].transform(lambda s: s.rolling(window, min_periods=1).max())
    rsv = (out["close"] - low_n) / (high_n - low_n).replace(0, 1e-9) * 100
    out["K"] = rsv.groupby(out["ts_code"]).transform(lambda s: s.ewm(alpha=1 / 3, adjust=False).mean())
    out["D"] = out.groupby("ts_code")["K"].transform(lambda s: s.ewm(alpha=1 / 3, adjust=False).mean())
    out["J"] = 3 * out["K"] - 2 * out["D"]
    return out
