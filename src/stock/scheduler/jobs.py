from functools import wraps

from stock.common.logger import get_logger

logger = get_logger(__name__)


def logged_job(name: str):
    def deco(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            logger.info(f"job start: {name}")
            try:
                result = func(*args, **kwargs)
                logger.info(f"job success: {name}")
                return result
            except Exception:
                logger.exception(f"job failed: {name}")
                raise

        return wrapper

    return deco
