import pandas as pd


def add_ma(df: pd.DataFrame, windows: tuple[int, ...] = (5, 10, 20, 30, 60)) -> pd.DataFrame:
    out = df.sort_values(["ts_code", "trade_date"]).copy()
    for window in windows:
        out[f"MA{window}"] = out.groupby("ts_code")["close"].transform(lambda s: s.rolling(window, min_periods=1).mean())
    out["is_ma_bullish"] = (out["MA5"] > out["MA10"]) & (out["MA10"] > out["MA20"]) & (out["MA20"] > out["MA60"])
    return out
