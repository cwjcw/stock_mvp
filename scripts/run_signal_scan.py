import argparse

import pandas as pd
from stock.common.config import get_settings
from stock.common.logger import get_logger
from stock.data_source.base import mock_daily_frame
from stock.database.parquet_store import ParquetStore
from stock.factors.factor_engine import calculate_factors
from stock.strategies.low_position_reversal import LowPositionReversalStrategy
from stock.strategies.multi_factor_score import MultiFactorScoreStrategy
from stock.strategies.strong_stock_pullback import StrongStockPullbackStrategy
from stock.strategies.trend_breakout import TrendBreakoutStrategy
from stock.universe.stock_pool import build_stock_pool

logger = get_logger(__name__)


def enrich_with_stock_basic(df: pd.DataFrame) -> pd.DataFrame:
    try:
        basic_df = ParquetStore().read_many("stock_basic")
        if not basic_df.empty:
            basic_df = basic_df.rename(columns={"name": "basic_name"})
            basic_df = basic_df[[c for c in ["ts_code", "basic_name", "industry", "market", "list_date"] if c in basic_df]]
        if basic_df.empty:
            return df
        out = df.merge(basic_df, on="ts_code", how="left")
        out["name"] = out["basic_name"].fillna(out.get("name", out["ts_code"]))
        return out.drop(columns=["basic_name"])
    except Exception as exc:
        logger.warning(f"stock basic enrichment skipped: {exc}")
        return df


def generate_selected_pool(trade_date: str, mock: bool = False) -> pd.DataFrame:
    store = ParquetStore()
    factors = store.read("factors", trade_date=trade_date)
    if factors.empty:
        df = mock_daily_frame("000001.SZ", trade_date, 140) if mock else store.read("kline_1d", trade_date=trade_date)
        factors = calculate_factors(df)
    latest = factors[factors["trade_date"] == trade_date].copy()
    latest = build_stock_pool(enrich_with_stock_basic(latest))
    selected = []
    for strategy in [TrendBreakoutStrategy(), StrongStockPullbackStrategy(), LowPositionReversalStrategy(), MultiFactorScoreStrategy()]:
        selected.append(strategy.select(latest))
    pool = pd.concat(selected, ignore_index=True) if selected else pd.DataFrame()
    if pool.empty:
        pool = latest.sort_values("total_score", ascending=False).head(20).copy()
        pool["strategy_tag"] = "fallback_score"
        pool["strategy_reason"] = "按综合评分兜底入池"
    pool = pool.sort_values("total_score", ascending=False).drop_duplicates("ts_code").reset_index(drop=True)
    cfg = get_settings().strategy_yaml.get("selected_pool", {})
    pool["rank_no"] = pool.index + 1
    pool["name"] = pool.get("name", pool["ts_code"])
    pool["strategy_tags"] = pool["strategy_tag"].map(lambda x: [x])
    pool["reason"] = pool.get("strategy_reason", pool.get("factor_reason", ""))
    pool["watch_price"] = pool["close"]
    pool["stop_loss_price"] = pool["close"] * (1 - cfg.get("stop_loss_pct", 0.06))
    pool["invalid_price"] = pool["close"] * (1 - cfg.get("invalid_pct", 0.08))
    pool["trade_date"] = trade_date
    cols = ["trade_date", "ts_code", "name", "total_score", "rank_no", "strategy_tags", "reason", "watch_price", "stop_loss_price", "invalid_price"]
    out = pool[cols]
    store.write(out, "selected_pool", trade_date=trade_date)
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--trade-date", required=True)
    parser.add_argument("--mock", action="store_true")
    args = parser.parse_args()
    pool = generate_selected_pool(args.trade_date, args.mock)
    print(f"selected_pool rows={len(pool)}")


if __name__ == "__main__":
    main()
