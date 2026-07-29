import pandas as pd


def add_candlestick(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    body = (out["close"] - out["open"]).abs()
    upper = out["high"] - out[["open", "close"]].max(axis=1)
    out["is_long_upper_shadow"] = upper > body * 2
    out["is_bullish_candle"] = out["close"] > out["open"]
    return out
