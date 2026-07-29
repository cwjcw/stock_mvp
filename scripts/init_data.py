from stock.data_sync.sync_stock_basic import sync_stock_basic
from stock.data_sync.sync_trade_calendar import sync_trade_calendar


if __name__ == "__main__":
    print("stock_basic", sync_stock_basic(mock=True))
    print("trade_calendar", sync_trade_calendar(mock=True))
