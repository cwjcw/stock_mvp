import pandas as pd


def add_rsi(df: pd.DataFrame, window: int = 14) -> pd.DataFrame:
    out = df.sort_values(["ts_code", "trade_date"]).copy()

    def calc(s: pd.Series) -> pd.Series:
        delta = s.diff()
        gain = delta.clip(lower=0).rolling(window, min_periods=1).mean()
        loss = (-delta.clip(upper=0)).rolling(window, min_periods=1).mean()
        rs = gain / loss.replace(0, 1e-9)
        return 100 - 100 / (1 + rs)

    out[f"RSI{window}"] = out.groupby("ts_code")["close"].transform(calc)
    return out
