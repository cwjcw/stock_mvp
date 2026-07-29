from __future__ import annotations

import pandas as pd

from stock.database.parquet_store import ParquetStore
from stock.factors.fundamental_factors import score_fundamental
from stock.factors.momentum_factors import score_momentum
from stock.factors.moneyflow_factors import score_moneyflow
from stock.factors.risk_factors import score_risk
from stock.factors.trend_factors import score_trend
from stock.factors.volume_factors import score_volume
from stock.indicators.atr import add_atr
from stock.indicators.boll import add_boll
from stock.indicators.candlestick import add_candlestick
from stock.indicators.kdj import add_kdj
from stock.indicators.ma import add_ma
from stock.indicators.macd import add_macd
from stock.indicators.rsi import add_rsi
from stock.indicators.volume_price import add_volume_price


def add_all_indicators(df: pd.DataFrame) -> pd.DataFrame:
    for func in (add_ma, add_macd, add_rsi, add_boll, add_kdj, add_atr, add_volume_price, add_candlestick):
        df = func(df)
    return df


def calculate_factors(df: pd.DataFrame) -> pd.DataFrame:
    out = add_all_indicators(df)
    out["trend_score"] = score_trend(out)
    out["momentum_score"] = score_momentum(out)
    out["volume_score"] = score_volume(out)
    out["moneyflow_score"] = score_moneyflow(out)
    out["fundamental_score"] = score_fundamental(out)
    out["risk_score"] = score_risk(out)
    out["total_score"] = (
        out["trend_score"] * 0.30
        + out["momentum_score"] * 0.20
        + out["volume_score"] * 0.20
        + out["moneyflow_score"] * 0.15
        + out["fundamental_score"] * 0.10
        - out["risk_score"] * 0.20
    )
    out["factor_reason"] = out.apply(lambda r: f"趋势{r.trend_score:.0f}/动量{r.momentum_score:.0f}/量能{r.volume_score:.0f}/风险{r.risk_score:.0f}", axis=1)
    return out


def calculate_and_save(df: pd.DataFrame, trade_date: str) -> pd.DataFrame:
    factors = calculate_factors(df)
    latest = factors[factors["trade_date"] == trade_date] if "trade_date" in factors else factors.tail(1)
    ParquetStore().write(factors, "factors", trade_date=trade_date)
    return latest
