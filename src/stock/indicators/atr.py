import pandas as pd


def add_atr(df: pd.DataFrame, window: int = 14) -> pd.DataFrame:
    out = df.sort_values(["ts_code", "trade_date"]).copy()
    prev_close = out.groupby("ts_code")["close"].shift(1)
    tr = pd.concat([(out["high"] - out["low"]).abs(), (out["high"] - prev_close).abs(), (out["low"] - prev_close).abs()], axis=1).max(axis=1)
    out["ATR"] = tr.groupby(out["ts_code"]).transform(lambda s: s.rolling(window, min_periods=1).mean())
    return out
