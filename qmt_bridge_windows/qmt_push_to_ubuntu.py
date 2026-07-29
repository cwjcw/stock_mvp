from __future__ import annotations

import time
from threading import Event

import requests


class UbuntuPusher:
    def __init__(self, base_url: str, subscriber, interval: int = 3, heartbeat_interval: int = 10):
        self.base_url = base_url.rstrip("/")
        self.subscriber = subscriber
        self.interval = interval
        self.heartbeat_interval = heartbeat_interval
        self.stop_event = Event()

    def push_once(self) -> dict:
        quotes = self.subscriber.realtime()
        resp = requests.post(f"{self.base_url}/api/realtime/qmt/push", json={"quotes": quotes}, timeout=5)
        resp.raise_for_status()
        return resp.json()

    def heartbeat_once(self) -> dict:
        resp = requests.post(f"{self.base_url}/api/qmt/heartbeat", json={"status": "ok"}, timeout=5)
        resp.raise_for_status()
        return resp.json()

    def loop(self):
        last_heartbeat = 0.0
        while not self.stop_event.is_set():
            try:
                self.push_once()
                now = time.time()
                if now - last_heartbeat >= self.heartbeat_interval:
                    self.heartbeat_once()
                    last_heartbeat = now
            except Exception as exc:
                print(f"push failed: {exc}")
            time.sleep(self.interval)
