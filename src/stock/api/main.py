from __future__ import annotations

from fastapi import FastAPI

from stock.api.routes_market import router as market_router
from stock.api.routes_selected_pool import router as pool_router
from stock.api.routes_signals import router as signals_router
from stock.api.routes_stocks import router as stocks_router
from stock.api.routes_tasks import router as tasks_router

app = FastAPI(title="A股选股与信号提醒系统", version="0.1.0")


def ok(data=None, message: str = "ok"):
    return {"success": True, "message": message, "data": data}


@app.get("/health")
def health():
    return ok({"service": "stock-api"})


app.include_router(stocks_router, prefix="/api")
app.include_router(market_router, prefix="/api")
app.include_router(signals_router, prefix="/api")
app.include_router(pool_router, prefix="/api")
app.include_router(tasks_router, prefix="/api")
