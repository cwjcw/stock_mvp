import requests

from stock.common.config import get_settings
from stock.common.logger import get_logger

logger = get_logger(__name__)


def send_server_chan(title: str, text: str, dry_run: bool = False) -> bool:
    key = get_settings().server_chan_send_key
    if dry_run or not key:
        logger.info(f"serverchan dry-run or not configured: {title} {text}")
        return False
    requests.post(f"https://sctapi.ftqq.com/{key}.send", data={"title": title, "desp": text}, timeout=5).raise_for_status()
    return True
