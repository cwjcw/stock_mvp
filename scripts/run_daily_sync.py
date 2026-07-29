import argparse

from stock.data_sync.sync_adj_factor import sync_adj_factor
from stock.data_sync.sync_daily_basic import sync_daily_basic
from stock.data_sync.sync_daily_kline import sync_daily_kline
from stock.data_sync.sync_news import (
    sync_tushare_announcements,
    sync_tushare_major_news,
    sync_tushare_news,
)
from stock.data_sync.sync_stock_basic import sync_stock_basic
from stock.data_sync.sync_trade_calendar import sync_trade_calendar


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--task",
        required=True,
        choices=[
            "stock_basic",
            "trade_calendar",
            "daily",
            "adj_factor",
            "daily_basic",
            "tushare_news",
            "tushare_major_news",
            "tushare_announcements",
            "info",
            "all",
        ],
    )
    parser.add_argument("--trade-date")
    parser.add_argument("--ts-code")
    parser.add_argument("--start-date", default="20240101")
    parser.add_argument("--end-date")
    parser.add_argument("--start-datetime")
    parser.add_argument("--end-datetime")
    parser.add_argument("--src")
    parser.add_argument("--mock", action="store_true")
    parser.add_argument("--real", action="store_true", help="Force real data source calls even if MOCK_MODE=true in .env")
    args = parser.parse_args()
    mock_mode = False if args.real else (True if args.mock else None)

    if args.task == "all":
        tasks = ["stock_basic", "trade_calendar", "daily", "adj_factor", "daily_basic"]
    elif args.task == "info":
        tasks = ["tushare_news", "tushare_major_news", "tushare_announcements"]
    else:
        tasks = [args.task]
    for task in tasks:
        if task == "stock_basic":
            count = sync_stock_basic(mock=mock_mode)
        elif task == "trade_calendar":
            count = sync_trade_calendar(start_date=args.start_date, end_date=args.end_date or "20261231", mock=mock_mode)
        elif task == "daily":
            count = sync_daily_kline(args.trade_date, args.ts_code, args.start_date, args.end_date, mock=mock_mode)
        elif task == "adj_factor":
            count = sync_adj_factor(args.trade_date, args.ts_code, args.start_date, args.end_date, mock=mock_mode)
        elif task == "daily_basic":
            count = sync_daily_basic(args.trade_date, args.ts_code, args.start_date, args.end_date, mock=mock_mode)
        elif task == "tushare_news":
            count = sync_tushare_news(args.start_datetime, args.end_datetime, args.src or "sina", mock=mock_mode)
        elif task == "tushare_major_news":
            count = sync_tushare_major_news(args.start_datetime, args.end_datetime, args.src or "", mock=mock_mode)
        else:
            count = sync_tushare_announcements(args.trade_date, args.ts_code, args.start_date, args.end_date, mock=mock_mode)
        print(f"{task}: rows={count}")


if __name__ == "__main__":
    main()
