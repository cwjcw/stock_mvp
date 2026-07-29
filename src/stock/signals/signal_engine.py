from __future__ import annotations

from datetime import datetime

import pandas as pd

from stock.alert.alert_manager import AlertManager
from stock.common.calendar import normalize_trade_date
from stock.data_source.akshare_client import AkShareClient
from stock.database.parquet_store import ParquetStore
from stock.signals.buy_signal import evaluate_buy
from stock.signals.risk_signal import evaluate_risk
from stock.signals.sell_signal import evaluate_sell
from stock.signals.signal_explainer import explain_signal
from stock.signals.signal_filter import SignalFilter


class SignalEngine:
    def __init__(self, mock: bool = False, dry_run: bool = False):
        self.mock = mock
        self.dry_run = dry_run
        self.filter = SignalFilter(dry_run=dry_run)
        self.alerts = AlertManager(dry_run=dry_run)

    def scan(self, trade_date: str | None = None) -> pd.DataFrame:
        trade_date = normalize_trade_date(trade_date)
        pool = ParquetStore().read("selected_pool", trade_date=trade_date)
        if pool.empty:
            return pd.DataFrame()
        ak = AkShareClient(mock=self.mock)
        results = []
        for row in pool.to_dict("records"):
            quote = ak.realtime_stock(row["ts_code"]) or {
                "ts_code": row["ts_code"],
                "price": row.get("watch_price"),
                "pct_chg": 0,
                "source": "mock",
            }
            for evaluator in (evaluate_risk, evaluate_sell, evaluate_buy):
                signal = evaluator(row, quote)
                if not signal:
                    continue
                if not self.filter.allow(row["ts_code"], signal["signal_type"]):
                    continue
                record = {
                    "ts_code": row["ts_code"],
                    "name": row.get("name"),
                    "trade_date": trade_date,
                    "signal_time": datetime.now(),
                    "signal_type": signal["signal_type"],
                    "signal_level": signal["signal_level"],
                    "strategy_name": ",".join(row.get("strategy_tags") or []),
                    "score": row.get("total_score"),
                    "price": quote.get("price"),
                    "reason": explain_signal(signal, row, quote),
                    "raw_data": {"pool": row, "quote": quote},
                    "pushed": False,
                }
                results.append(record)
                if signal["signal_level"] in {"S", "A"}:
                    self.alerts.push(record)
                    record["pushed"] = True
                break
        df = pd.DataFrame(results)
        if not df.empty:
            ParquetStore().write(df, "signals", trade_date=trade_date)
        return df
