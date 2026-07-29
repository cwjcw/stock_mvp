import argparse

from stock.data_source.base import mock_daily_frame
from stock.database.parquet_store import ParquetStore
from stock.factors.factor_engine import calculate_and_save


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--trade-date", required=True)
    parser.add_argument("--mock", action="store_true")
    args = parser.parse_args()
    store = ParquetStore()
    df = store.read("kline_1d", trade_date=args.trade_date)
    if df.empty and args.mock:
        df = mock_daily_frame("000001.SZ", args.trade_date, 140)
    latest = calculate_and_save(df, args.trade_date)
    print(f"factor rows={len(latest)}")


if __name__ == "__main__":
    main()
