from fastapi import APIRouter
from scripts.run_signal_scan import generate_selected_pool
from stock.factors.factor_engine import calculate_and_save
from stock.database.parquet_store import ParquetStore
from stock.signals.signal_engine import SignalEngine

router = APIRouter()


@router.get("/tasks")
def tasks():
    return {"success": True, "data": []}


@router.post("/strategy/run")
def strategy_run(payload: dict):
    df = generate_selected_pool(payload.get("trade_date"), payload.get("mock", True))
    return {"success": True, "data": {"rows": len(df)}}


@router.post("/factor/run")
def factor_run(payload: dict):
    trade_date = payload.get("trade_date")
    df = ParquetStore().read("kline_1d", trade_date=trade_date)
    out = calculate_and_save(df, trade_date)
    return {"success": True, "data": {"rows": len(out)}}


@router.post("/signal/scan")
def signal_scan(payload: dict):
    df = SignalEngine(mock=payload.get("mock", True), dry_run=payload.get("dry_run", True)).scan(payload.get("trade_date"))
    return {"success": True, "data": {"rows": len(df)}}
