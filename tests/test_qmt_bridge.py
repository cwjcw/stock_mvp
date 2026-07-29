import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "qmt_bridge_windows"))

from qmt_subscribe import standardize_tick


def test_standardize_tick():
    tick = standardize_tick("000001.SZ", {"lastPrice": 11.0, "lastClose": 10.0, "volume": 100})
    assert tick["ts_code"] == "000001.SZ"
    assert tick["price"] == 11.0
    assert round(tick["pct_chg"], 2) == 10.0
