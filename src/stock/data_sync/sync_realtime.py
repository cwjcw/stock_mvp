from stock.data_source.akshare_client import AkShareClient
from stock.database.parquet_store import ParquetStore


def sync_realtime(mock: bool | None = None) -> int:
    df = AkShareClient(mock=mock).realtime_all()
    ParquetStore().write(df, "realtime", trade_date="latest")
    return len(df)
