from stock.data_source.tushare_client import TushareClient
from stock.database.parquet_store import ParquetStore


def sync_daily_kline(trade_date: str | None = None, ts_code: str | None = None, start_date: str | None = None, end_date: str | None = None, mock: bool | None = None) -> int:
    df = TushareClient(mock=mock).daily(trade_date=trade_date, ts_code=ts_code, start_date=start_date, end_date=end_date)
    partition_date = trade_date or end_date or (df["trade_date"].max() if not df.empty else "unknown")
    ParquetStore().write(df, "kline_1d", trade_date=str(partition_date))
    return len(df)
