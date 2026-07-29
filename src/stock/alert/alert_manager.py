from __future__ import annotations

from stock.alert.feishu import send_feishu
from stock.alert.server_chan import send_server_chan
from stock.alert.wechat import send_wechat


class AlertManager:
    def __init__(self, dry_run: bool = False):
        self.dry_run = dry_run

    def format_signal(self, signal: dict) -> str:
        return f"""【A股信号提醒】

股票：{signal.get('name')} {signal.get('ts_code')}
信号：{signal.get('signal_type')}
等级：{signal.get('signal_level')}
现价：{signal.get('price')}
策略：{signal.get('strategy_name')}
触发时间：{signal.get('signal_time')}

触发原因：
1. {signal.get('reason')}

风险提示：
1. 请结合仓位和大盘环境人工确认，本系统不自动下单。
2. 失效价和止损价仅供提醒。"""

    def push(self, signal: dict) -> None:
        text = self.format_signal(signal)
        send_wechat(text, self.dry_run)
        send_server_chan("A股信号提醒", text, self.dry_run)
        send_feishu(text, self.dry_run)
