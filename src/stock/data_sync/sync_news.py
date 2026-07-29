from stock.common.config import get_settings
from stock.data_source.akshare_client import AkShareClient
from stock.data_source.tushare_client import TushareClient
from stock.database.parquet_store import ParquetStore


def sync_news(ts_code: str | None = None, mock: bool | None = None) -> int:
    df = AkShareClient(mock=mock).news(ts_code)
    ParquetStore().write(df, "news", ts_code=ts_code or "all")
    return len(df)


def _write_tushare_info(df, dataset: str, partition: dict) -> int:
    store = ParquetStore()
    raw_store = ParquetStore(get_settings().raw_path / "tushare")
    store.write(df, dataset, **partition)
    raw_store.write(df, dataset, **partition)
    return len(df)


def sync_tushare_news(
    start_datetime: str | None = None,
    end_datetime: str | None = None,
    src: str = "sina",
    mock: bool | None = None,
) -> int:
    df = TushareClient(mock=mock).news(start_datetime=start_datetime, end_datetime=end_datetime, src=src)
    date_key = (start_datetime or "latest").split(" ")[0].replace("-", "")
    return _write_tushare_info(df, "tushare_news", {"date": date_key, "src": src or "all"})


def sync_tushare_major_news(
    start_datetime: str | None = None,
    end_datetime: str | None = None,
    src: str = "",
    mock: bool | None = None,
) -> int:
    df = TushareClient(mock=mock).major_news(start_datetime=start_datetime, end_datetime=end_datetime, src=src)
    date_key = (start_datetime or "latest").split(" ")[0].replace("-", "")
    return _write_tushare_info(df, "tushare_major_news", {"date": date_key, "src": src or "all"})


def sync_tushare_announcements(
    ann_date: str | None = None,
    ts_code: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    mock: bool | None = None,
) -> int:
    df = TushareClient(mock=mock).announcements(
        ann_date=ann_date,
        ts_code=ts_code,
        start_date=start_date,
        end_date=end_date,
    )
    date_key = ann_date or start_date or end_date or "latest"
    return _write_tushare_info(df, "tushare_announcements", {"date": date_key, "ts_code": ts_code or "all"})
