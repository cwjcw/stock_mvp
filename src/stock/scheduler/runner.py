from apscheduler.schedulers.blocking import BlockingScheduler

from stock.common.logger import get_logger
from stock.scheduler.daily_jobs import run_daily_sync
from stock.scheduler.realtime_jobs import run_realtime_signal_scan

logger = get_logger(__name__)


def main():
    scheduler = BlockingScheduler(timezone="Asia/Shanghai")
    scheduler.add_job(run_daily_sync, "cron", hour=15, minute=10, kwargs={"mock": True}, id="daily_sync")
    scheduler.add_job(run_realtime_signal_scan, "cron", hour="9-14", second="*/5", kwargs={"mock": True}, id="realtime_scan")
    logger.info("scheduler started")
    scheduler.start()


if __name__ == "__main__":
    main()
