from stock.data_source.tushare_client import TushareClient
from stock.database.parquet_store import ParquetStore


def sync_daily_basic(trade_date: str | None = None, ts_code: str | None = None, start_date: str | None = None, end_date: str | None = None, mock: bool | None = None) -> int:
    df = TushareClient(mock=mock).daily_basic(trade_date=trade_date, ts_code=ts_code, start_date=start_date, end_date=end_date)
    ParquetStore().write(df, "daily_basic", trade_date=str(trade_date or end_date or "latest"))
    return len(df)
