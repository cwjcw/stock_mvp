from __future__ import annotations

import requests

from stock.common.config import get_settings
from stock.common.logger import get_logger
from stock.data_source.base import BaseDataSource

logger = get_logger(__name__)


class QmtClient(BaseDataSource):
    def __init__(self, mock: bool | None = None):
        settings = get_settings()
        super().__init__(settings.mock_mode if mock is None else mock)
        self.base_url = f"http://{settings.qmt_windows_host}:{settings.qmt_windows_port}"

    def health(self) -> dict:
        if self.mock:
            return {"source": "qmt", "mock": True, "ok": True}
        try:
            session = requests.Session()
            session.trust_env = False
            return session.get(f"{self.base_url}/health", timeout=3).json()
        except Exception as exc:
            logger.warning(f"qmt health failed: {exc}")
            return {"source": "qmt", "ok": False, "error": str(exc)}

    def realtime(self, codes: list[str]) -> list[dict]:
        if self.mock:
            return [{"ts_code": code, "price": 12.6, "pct_chg": 2.5, "source": "mock_qmt"} for code in codes]
        session = requests.Session()
        session.trust_env = False
        resp = session.get(f"{self.base_url}/qmt/realtime", params={"codes": ",".join(codes)}, timeout=5)
        resp.raise_for_status()
        return resp.json().get("data", [])
