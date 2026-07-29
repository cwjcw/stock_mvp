from stock.data_source.tushare_client import TushareClient
from stock.database.parquet_store import ParquetStore


def sync_stock_basic(mock: bool | None = None) -> int:
    df = TushareClient(mock=mock).stock_basic()
    ParquetStore().write(df, "stock_basic", trade_date="latest")
    return len(df)
