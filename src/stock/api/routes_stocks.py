from fastapi import APIRouter
from stock.database.parquet_store import ParquetStore

router = APIRouter()


@router.get("/stocks")
def stocks():
    df = ParquetStore().read_many("stock_basic").head(500)
    return {"success": True, "data": df.to_dict("records")}


@router.get("/stocks/{ts_code}")
def stock(ts_code: str):
    df = ParquetStore().read_many("stock_basic")
    rows = df[df["ts_code"].astype(str).str.upper() == ts_code.upper()] if not df.empty else df
    return {"success": True, "data": None if rows.empty else rows.iloc[0].to_dict()}
