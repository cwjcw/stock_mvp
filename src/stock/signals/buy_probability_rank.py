from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from stock.indicators.boll import add_boll
from stock.indicators.kdj import add_kdj
from stock.indicators.ma import add_ma
from stock.indicators.macd import add_macd
from stock.indicators.rsi import add_rsi


@dataclass(frozen=True)
class BuyProbabilityConfig:
    buy_threshold: int = 65
    watch_threshold: int = 50


def add_short_term_indicators(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for func in (add_ma, add_macd, add_rsi, add_boll, add_kdj):
        out = func(out)
    out = out.sort_values(["ts_code", "trade_date"]).copy()
    out["amount_ma20"] = out.groupby("ts_code")["amount"].transform(lambda s: s.rolling(20, min_periods=1).mean())
    close_group = out.groupby("ts_code")["close"]
    amount_group = out.groupby("ts_code")["amount"]
    out["ret_5d"] = close_group.pct_change(5) * 100
    out["ret_20d"] = close_group.pct_change(20) * 100
    out["daily_ret"] = close_group.pct_change() * 100
    out["volatility_20d"] = out.groupby("ts_code")["daily_ret"].transform(lambda s: s.rolling(20, min_periods=5).std())
    rolling_high_20 = out.groupby("ts_code")["high"].transform(lambda s: s.rolling(20, min_periods=5).max())
    rolling_low_20 = out.groupby("ts_code")["low"].transform(lambda s: s.rolling(20, min_periods=5).min())
    out["drawdown_20d"] = (out["close"] / rolling_high_20 - 1) * 100
    out["breakout_20d"] = out["close"] / rolling_high_20 * 100
    amount_std_20 = amount_group.transform(lambda s: s.rolling(20, min_periods=5).std())
    out["amount_zscore_20d"] = (out["amount"] - out["amount_ma20"]) / amount_std_20.replace(0, pd.NA)
    out["range_position_20d"] = (out["close"] - rolling_low_20) / (rolling_high_20 - rolling_low_20).replace(0, pd.NA) * 100
    return out


def score_short_term_buy(row: pd.Series) -> tuple[int, str, str]:
    score = 50
    reasons: list[str] = []

    if row.MA5 > row.MA10 > row.MA20:
        score += 18
        reasons.append("多头排列")
    elif row.close > row.MA20:
        score += 8
        reasons.append("站上MA20")
    else:
        score -= 18
        reasons.append("弱于MA20")

    if row.MACD_DIF > row.MACD_DEA and row.MACD > 0:
        score += 12
        reasons.append("MACD多头")
    elif row.MACD < 0:
        score -= 10
        reasons.append("MACD转弱")

    dist5 = (row.close / row.MA5 - 1) * 100 if row.MA5 else 0
    dist20 = (row.close / row.MA20 - 1) * 100 if row.MA20 else 0

    if -2 <= dist5 <= 5:
        score += 10
        reasons.append("贴近MA5")
    elif 5 < dist5 <= 12:
        score += 2
        reasons.append("略偏离MA5")
    elif dist5 > 12:
        score -= 18
        reasons.append("严重偏离MA5")
    elif dist5 < -4:
        score -= 8
        reasons.append("跌离MA5")

    if 0 <= dist20 <= 15:
        score += 6
        reasons.append("MA20上方不远")
    elif dist20 > 25:
        score -= 12
        reasons.append("远离MA20")
    elif dist20 < 0:
        score -= 12
        reasons.append("跌破MA20")

    if row.RSI14 < 35:
        score += 6
        reasons.append("RSI偏低")
    elif 45 <= row.RSI14 <= 70:
        score += 8
        reasons.append("RSI健康")
    elif 70 < row.RSI14 <= 80:
        score -= 5
        reasons.append("RSI偏热")
    elif row.RSI14 > 80:
        score -= 16
        reasons.append("RSI过热")

    if row.close > row.BOLL_UPPER:
        score -= 12
        reasons.append("突破BOLL上轨过热")
    elif row.close >= row.BOLL_MID:
        score += 4
        reasons.append("BOLL中轨上方")

    amount_ratio = row.amount / row.amount_ma20 if row.amount_ma20 else 1
    if amount_ratio > 3 and row.pct_chg > 8:
        score -= 10
        reasons.append("巨量急涨")
    elif amount_ratio > 2 and row.pct_chg < 0:
        score -= 12
        reasons.append("放量下跌")
    elif 1.1 <= amount_ratio <= 2 and row.pct_chg > 0:
        score += 5
        reasons.append("温和放量上涨")

    if row.pct_chg > 10:
        score -= 8
        reasons.append("当日涨幅过大")
    elif 3 <= row.pct_chg <= 8:
        score += 5
        reasons.append("趋势阳线")
    elif row.pct_chg < -5:
        score -= 10
        reasons.append("短线破坏")

    ret_5d = row.get("ret_5d")
    ret_20d = row.get("ret_20d")
    volatility_20d = row.get("volatility_20d")
    drawdown_20d = row.get("drawdown_20d")
    breakout_20d = row.get("breakout_20d")
    amount_zscore_20d = row.get("amount_zscore_20d")

    if pd.notna(ret_5d):
        if 2 <= ret_5d <= 12:
            score += 6
            reasons.append("5日动量健康")
        elif ret_5d > 25:
            score -= 10
            reasons.append("5日涨幅过热")
        elif ret_5d < -8:
            score -= 8
            reasons.append("5日转弱")

    if pd.notna(ret_20d):
        if 5 <= ret_20d <= 35:
            score += 6
            reasons.append("20日趋势向上")
        elif ret_20d > 70:
            score -= 12
            reasons.append("20日涨幅过热")
        elif ret_20d < -12:
            score -= 8
            reasons.append("20日趋势偏弱")

    if pd.notna(volatility_20d):
        if volatility_20d <= 2.5:
            score += 4
            reasons.append("波动可控")
        elif volatility_20d > 7:
            score -= 8
            reasons.append("波动过大")

    if pd.notna(drawdown_20d):
        if -8 <= drawdown_20d <= -1:
            score += 5
            reasons.append("健康回撤")
        elif drawdown_20d < -18:
            score -= 10
            reasons.append("回撤过深")

    if pd.notna(breakout_20d):
        if 96 <= breakout_20d <= 101:
            score += 5
            reasons.append("接近20日新高")
        elif breakout_20d > 105:
            score -= 6
            reasons.append("突破后偏离")

    if pd.notna(amount_zscore_20d):
        if 0.5 <= amount_zscore_20d <= 2.5 and row.pct_chg >= 0:
            score += 5
            reasons.append("量能确认")
        elif amount_zscore_20d > 3 and row.pct_chg < 0:
            score -= 8
            reasons.append("异常放量下跌")

    if bool(row.get("is_realtime_partial", False)):
        progress = float(row.get("realtime_progress_ratio", 1.0) or 1.0)
        if progress < 0.25:
            score -= 6
            reasons.append("早盘临时K线")
        elif progress < 0.6:
            score -= 3
            reasons.append("盘中临时K线")
        else:
            reasons.append("盘中数据")

    probability = max(5, min(95, round(score)))
    if probability >= BuyProbabilityConfig.buy_threshold:
        decision = "买入/加仓"
    elif probability >= BuyProbabilityConfig.watch_threshold:
        decision = "观察/小仓"
    else:
        decision = "不买"
    return probability, decision, "、".join(reasons[:6])


def rank_latest_buy_probability(price_df: pd.DataFrame, stock_basic: pd.DataFrame | None = None) -> pd.DataFrame:
    if price_df.empty:
        return pd.DataFrame()

    scored = add_short_term_indicators(price_df)
    latest_idx = scored.groupby("ts_code")["trade_date"].idxmax()
    latest = scored.loc[latest_idx].copy()

    scored_rows = latest.apply(score_short_term_buy, axis=1, result_type="expand")
    latest["buy_probability"] = scored_rows[0]
    latest["decision"] = scored_rows[1]
    latest["reason"] = scored_rows[2]
    latest["close_vs_ma5_pct"] = (latest["close"] / latest["MA5"] - 1) * 100
    latest["close_vs_ma20_pct"] = (latest["close"] / latest["MA20"] - 1) * 100
    latest["amount_ratio_vs_20d"] = latest["amount"] / latest["amount_ma20"].replace(0, pd.NA)

    if stock_basic is not None and not stock_basic.empty:
        cols = [c for c in ["ts_code", "name", "industry", "market", "concepts"] if c in stock_basic.columns]
        latest = latest.merge(stock_basic[cols], on="ts_code", how="left")

    columns = [
        "trade_date",
        "ts_code",
        "name",
        "industry",
        "market",
        "concepts",
        "close",
        "pct_chg",
        "buy_probability",
        "decision",
        "reason",
        "MA5",
        "MA10",
        "MA20",
        "MA60",
        "MACD",
        "RSI14",
        "BOLL_UPPER",
        "BOLL_MID",
        "K",
        "D",
        "J",
        "close_vs_ma5_pct",
        "close_vs_ma20_pct",
        "amount_ratio_vs_20d",
        "ret_5d",
        "ret_20d",
        "volatility_20d",
        "drawdown_20d",
        "breakout_20d",
        "amount_zscore_20d",
        "range_position_20d",
        "amount",
        "amount_partial",
        "volume",
        "volume_partial",
        "realtime_progress_ratio",
        "is_realtime_partial",
        "source",
    ]
    existing_columns = [c for c in columns if c in latest.columns]
    return latest.sort_values(["buy_probability", "amount"], ascending=[False, False])[existing_columns].reset_index(drop=True)


def append_realtime_snapshot(history: pd.DataFrame, realtime: pd.DataFrame, ts_codes: set[str] | None = None) -> pd.DataFrame:
    if realtime.empty:
        return history
    if ts_codes:
        realtime = realtime[realtime["ts_code"].isin(ts_codes)]
    if realtime.empty:
        return history
    key_cols = ["ts_code", "trade_date"]
    without_realtime_day = history.merge(realtime[key_cols], on=key_cols, how="left", indicator=True)
    without_realtime_day = without_realtime_day[without_realtime_day["_merge"] == "left_only"].drop(columns=["_merge"])
    return pd.concat([without_realtime_day, realtime], ignore_index=True)


def filter_universe(stock_basic: pd.DataFrame, include_st: bool = False, include_kcb: bool = False) -> pd.DataFrame:
    if stock_basic.empty:
        return stock_basic
    out = stock_basic.copy()
    if not include_st and "name" in out.columns:
        out = out[~out["name"].astype(str).str.contains("ST", case=False, na=False)]
    if not include_kcb:
        if "market" in out.columns:
            out = out[out["market"] != "科创板"]
        out = out[~out["ts_code"].astype(str).str.startswith("688")]
    return out
