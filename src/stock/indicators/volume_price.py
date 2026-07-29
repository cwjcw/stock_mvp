import pandas as pd


def add_volume_price(df: pd.DataFrame) -> pd.DataFrame:
    out = df.sort_values(["ts_code", "trade_date"]).copy()
    out["VOL_MA5"] = out.groupby("ts_code")["volume"].transform(lambda s: s.rolling(5, min_periods=1).mean())
    out["VOL_MA20"] = out.groupby("ts_code")["volume"].transform(lambda s: s.rolling(20, min_periods=1).mean())
    out["volume_ratio"] = out["volume"] / out["VOL_MA20"].replace(0, 1e-9)
    for n in (5, 20, 60):
        out[f"ret_{n}d"] = out.groupby("ts_code")["close"].pct_change(n) * 100
    high20 = out.groupby("ts_code")["high"].transform(lambda s: s.rolling(20, min_periods=1).max())
    out["is_near_20d_high"] = out["close"] >= high20 * 0.98
    out["amplitude"] = (out["high"] - out["low"]) / out["pre_close"].replace(0, 1e-9) * 100
    return out
