from __future__ import annotations

import threading
from pathlib import Path

import uvicorn
import yaml
from fastapi import FastAPI

from qmt_account import QmtAccount
from qmt_push_to_ubuntu import UbuntuPusher
from qmt_subscribe import QmtSubscriber

CONFIG = yaml.safe_load((Path(__file__).parent / "config.yaml").read_text(encoding="utf-8"))
MOCK = bool(CONFIG.get("mock_qmt", True))
subscriber = QmtSubscriber(mock_qmt=MOCK)
account = QmtAccount(mock_qmt=MOCK)
app = FastAPI(title="QMT Bridge")
pusher = UbuntuPusher(
    CONFIG["ubuntu_api_base_url"],
    subscriber,
    interval=int(CONFIG.get("push_interval_seconds", 3)),
    heartbeat_interval=int(CONFIG.get("heartbeat_interval_seconds", 10)),
)


@app.on_event("startup")
def startup():
    threading.Thread(target=pusher.loop, daemon=True).start()


@app.get("/health")
def health():
    return {"ok": True, "mock_qmt": MOCK}


@app.get("/qmt/status")
def status():
    return {"mock_qmt": MOCK, "subscribed": sorted(subscriber.codes)}


@app.get("/qmt/account")
def get_account():
    return account.account()


@app.get("/qmt/positions")
def positions():
    return {"data": account.positions()}


@app.post("/qmt/subscribe")
def subscribe(payload: dict):
    return subscriber.subscribe(payload.get("codes", []))


@app.post("/qmt/unsubscribe")
def unsubscribe(payload: dict):
    return subscriber.unsubscribe(payload.get("codes", []))


@app.get("/qmt/realtime")
def realtime(codes: str = ""):
    code_list = [c for c in codes.split(",") if c]
    return {"data": subscriber.realtime(code_list)}


if __name__ == "__main__":
    uvicorn.run(app, host=CONFIG["server"]["host"], port=int(CONFIG["server"]["port"]))
