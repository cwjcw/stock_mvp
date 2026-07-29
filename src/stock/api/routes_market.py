from datetime import datetime

from fastapi import APIRouter

from stock.data_source.akshare_client import AkShareClient
from stock.database.parquet_store import ParquetStore

router = APIRouter()
_quotes: dict[str, dict] = {}


@router.get("/market/daily/{ts_code}")
def daily(ts_code: str):
    df = ParquetStore().read_many("kline_1d")
    if not df.empty:
        df = df[df["ts_code"] == ts_code].tail(200)
    return {"success": True, "data": df.to_dict("records")}


@router.get("/market/realtime/{ts_code}")
def realtime(ts_code: str):
    quote = _quotes.get(ts_code.upper())
    if quote:
        return {"success": True, "data": quote}
    return {"success": True, "data": AkShareClient().realtime_stock(ts_code)}


@router.post("/realtime/qmt/push")
def qmt_push(payload: dict):
    quotes = payload.get("quotes", payload if isinstance(payload, list) else [])
    for quote in quotes:
        if quote.get("ts_code"):
            _quotes[quote["ts_code"].upper()] = quote
    return {"success": True, "data": {"count": len(quotes)}}


@router.post("/qmt/heartbeat")
def qmt_heartbeat(payload: dict | None = None):
    _quotes["qmt:heartbeat"] = {"payload": payload or {}, "time": datetime.now().isoformat()}
    return {"success": True, "data": "ok"}
