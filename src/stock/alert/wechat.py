import requests

from stock.common.config import get_settings
from stock.common.logger import get_logger

logger = get_logger(__name__)


def send_wechat(text: str, dry_run: bool = False) -> bool:
    url = get_settings().wechat_webhook
    if dry_run or not url:
        logger.info(f"wechat dry-run or not configured: {text}")
        return False
    requests.post(url, json={"msgtype": "text", "text": {"content": text}}, timeout=5).raise_for_status()
    return True
