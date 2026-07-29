from pathlib import Path

import pandas as pd

from stock.universe import selected_pool_service as service


def test_normalize_selected_pool():
    df = pd.DataFrame(
        [
            {
                "trade_date": "20260522",
                "ts_code": " 000001.sz ",
                "name": "平安银行",
                "total_score": "10",
                "rank_no": 2,
                "strategy_tags": "manual,test",
                "reason": None,
                "watch_price": "10.5",
                "stop_loss_price": "9.8",
                "invalid_price": "9.5",
            }
        ]
    )
    out = service.normalize_selected_pool(df, "20260522")
    assert out.iloc[0]["ts_code"] == "000001.SZ"
    assert out.iloc[0]["strategy_tags"] == ["manual", "test"]
    assert out.iloc[0]["rank_no"] == 1
