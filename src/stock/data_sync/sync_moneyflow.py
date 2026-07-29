from stock.data_source.akshare_client import AkShareClient
from stock.database.parquet_store import ParquetStore


def sync_moneyflow(trade_date: str | None = None, mock: bool | None = None) -> int:
    df = AkShareClient(mock=mock).moneyflow(trade_date)
    ParquetStore().write(df, "moneyflow", trade_date=str(trade_date or "latest"))
    return len(df)
