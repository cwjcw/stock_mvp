from fastapi import APIRouter

from stock.common.calendar import normalize_trade_date
from stock.database.parquet_store import ParquetStore

router = APIRouter()


@router.get("/selected-pool/today")
def today():
    df = ParquetStore().read("selected_pool", trade_date=normalize_trade_date())
    if df.empty:
        df = ParquetStore().read_many("selected_pool")
        if not df.empty and "trade_date" in df.columns:
            latest = str(df["trade_date"].max())
            df = df[df["trade_date"].astype(str) == latest]
    return {"success": True, "data": df.to_dict("records")}


@router.get("/selected-pool/{trade_date}")
def by_date(trade_date: str):
    df = ParquetStore().read("selected_pool", trade_date=trade_date)
    return {"success": True, "data": df.to_dict("records")}
