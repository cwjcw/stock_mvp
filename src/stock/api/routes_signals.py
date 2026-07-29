from fastapi import APIRouter

from stock.common.calendar import normalize_trade_date
from stock.database.parquet_store import ParquetStore

router = APIRouter()


@router.get("/signals/today")
def today():
    df = ParquetStore().read("signals", trade_date=normalize_trade_date())
    if df.empty:
        df = ParquetStore().read_many("signals")
        if not df.empty and "trade_date" in df.columns:
            latest = str(df["trade_date"].max())
            df = df[df["trade_date"].astype(str) == latest]
    return {"success": True, "data": df.tail(200).to_dict("records")}


@router.get("/signals/history")
def history():
    df = ParquetStore().read_many("signals")
    return {"success": True, "data": df.tail(1000).to_dict("records")}


@router.get("/signals/{ts_code}")
def by_code(ts_code: str):
    df = ParquetStore().read_many("signals")
    if not df.empty:
        df = df[df["ts_code"] == ts_code]
    return {"success": True, "data": df.tail(200).to_dict("records")}
