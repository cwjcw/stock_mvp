from stock.data_source.tushare_client import TushareClient
from stock.database.parquet_store import ParquetStore


def sync_trade_calendar(start_date: str = "20240101", end_date: str = "20261231", mock: bool | None = None) -> int:
    df = TushareClient(mock=mock).trade_calendar(start_date, end_date)
    ParquetStore().write(df, "trade_calendar", trade_date="latest")
    return len(df)
