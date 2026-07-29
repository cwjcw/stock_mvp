import pandas as pd


def add_macd(df: pd.DataFrame, fast: int = 12, slow: int = 26, signal: int = 9) -> pd.DataFrame:
    out = df.sort_values(["ts_code", "trade_date"]).copy()
    g = out.groupby("ts_code")["close"]
    ema_fast = g.transform(lambda s: s.ewm(span=fast, adjust=False).mean())
    ema_slow = g.transform(lambda s: s.ewm(span=slow, adjust=False).mean())
    out["MACD_DIF"] = ema_fast - ema_slow
    out["MACD_DEA"] = out.groupby("ts_code")["MACD_DIF"].transform(lambda s: s.ewm(span=signal, adjust=False).mean())
    out["MACD"] = (out["MACD_DIF"] - out["MACD_DEA"]) * 2
    return out
