from stock.scheduler.jobs import logged_job
from stock.signals.signal_engine import SignalEngine


@logged_job("realtime_signal_scan")
def run_realtime_signal_scan(mock: bool = True):
    return SignalEngine(mock=mock, dry_run=mock).scan()
