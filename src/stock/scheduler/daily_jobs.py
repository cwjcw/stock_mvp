from stock.data_sync.sync_adj_factor import sync_adj_factor
from stock.data_sync.sync_daily_basic import sync_daily_basic
from stock.data_sync.sync_daily_kline import sync_daily_kline
from stock.data_sync.sync_stock_basic import sync_stock_basic
from stock.data_sync.sync_trade_calendar import sync_trade_calendar
from stock.scheduler.jobs import logged_job


@logged_job("daily_sync")
def run_daily_sync(trade_date: str | None = None, mock: bool = True):
    sync_stock_basic(mock=mock)
    sync_trade_calendar(mock=mock)
    sync_daily_kline(trade_date=trade_date, mock=mock)
    sync_adj_factor(trade_date=trade_date, mock=mock)
    sync_daily_basic(trade_date=trade_date, mock=mock)
