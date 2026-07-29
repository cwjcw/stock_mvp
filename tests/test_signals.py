from stock.signals.buy_signal import evaluate_buy
from stock.signals.risk_signal import evaluate_risk


def test_buy_signal():
    signal = evaluate_buy({"watch_price": 10}, {"price": 10.1, "pct_chg": 2})
    assert signal["signal_type"] == "BUY"


def test_risk_signal():
    signal = evaluate_risk({"invalid_price": 9}, {"price": 8.8, "pct_chg": -1})
    assert signal["signal_type"] == "RISK"
