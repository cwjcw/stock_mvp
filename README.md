# A股选股 + 买卖信号提醒系统

这是一个面向 A 股的 MVP：Tushare 历史数据同步，AkShare 补充实时行情、资金流和资讯，Windows QMT bridge 提供更稳定的盘中行情，Ubuntu 主项目完成因子、选股池、盘中信号、API、Streamlit 看板和通知推送。

系统只做提醒，不做自动下单。

## 架构

- Ubuntu：Parquet、数据同步、指标/因子、策略、信号、FastAPI、Streamlit、APScheduler。
- Windows QMT 虚拟机：`qmt_bridge_windows/`，只读取行情和账户，主动推送到 Ubuntu。
- 存储：行情、因子、选股池和信号落 Parquet。

## 安装

```bash
uv venv
source .venv/bin/activate
uv pip install -e ".[dev]"
cp .env.example .env
```

## 配置

`.env.example` 已包含所有变量模板。生产使用时复制为 `.env` 后修改：

- `TUSHARE_TOKEN`：你的 Tushare token。
- `WECHAT_WEBHOOK`：企业微信机器人 Webhook，可为空。
- `SERVER_CHAN_SEND_KEY`：方糖 ServerChan SendKey，可为空。
- `FEISHU_WEBHOOK`：飞书机器人 Webhook，可为空。
- `QMT_WINDOWS_HOST` / `QMT_WINDOWS_PORT`：Windows QMT bridge 地址。
- `UBUNTU_API_BASE_URL`：Ubuntu FastAPI 地址。
- `MOCK_MODE` / `DRY_RUN`：外部接口和通知的 mock/dry-run 开关。

## Tushare 同步

```bash
python scripts/run_daily_sync.py --task stock_basic --mock
python scripts/run_daily_sync.py --task trade_calendar --mock
python scripts/run_daily_sync.py --task daily --trade-date 20260522 --mock
python scripts/run_daily_sync.py --task daily --ts-code 000001.SZ --start-date 20240101 --end-date 20260522 --mock
python scripts/run_daily_sync.py --task adj_factor --trade-date 20260522 --mock
python scripts/run_daily_sync.py --task daily_basic --trade-date 20260522 --mock
```

如果 `.env` 里 `MOCK_MODE=true`，使用 `--real` 可强制请求真实 Tushare 接口。

### Tushare 资讯 / 公告

按 Tushare skill 的资讯接口分类，项目支持：

- `news`：新闻快讯。
- `major_news`：长篇新闻通讯。
- `anns_d`：上市公司公告。

mock 验证：

```bash
python scripts/run_daily_sync.py --task tushare_news --start-datetime "2026-05-22 09:00:00" --end-datetime "2026-05-22 15:00:00" --mock
python scripts/run_daily_sync.py --task tushare_major_news --start-datetime "2026-05-22 09:00:00" --end-datetime "2026-05-22 15:00:00" --mock
python scripts/run_daily_sync.py --task tushare_announcements --trade-date 20260522 --mock
python scripts/run_daily_sync.py --task info --start-datetime "2026-05-22 09:00:00" --end-datetime "2026-05-22 15:00:00" --trade-date 20260522 --mock
```

真实抓取示例：

```bash
python scripts/run_daily_sync.py --task tushare_news --start-datetime "2026-05-22 09:00:00" --end-datetime "2026-05-22 15:00:00" --src sina
python scripts/run_daily_sync.py --task tushare_major_news --start-datetime "2026-05-22 09:00:00" --end-datetime "2026-05-22 15:00:00"
python scripts/run_daily_sync.py --task tushare_announcements --trade-date 20260522
```

如果 `.env` 里仍保留 `MOCK_MODE=true`，真实抓取请加 `--real`：

```bash
python scripts/run_daily_sync.py --task tushare_news --start-datetime "2026-05-22 09:00:00" --end-datetime "2026-05-22 15:00:00" --src sina --real
python scripts/run_daily_sync.py --task tushare_major_news --start-datetime "2026-05-22 09:00:00" --end-datetime "2026-05-22 15:00:00" --real
python scripts/run_daily_sync.py --task tushare_announcements --trade-date 20260522 --real
```

资讯数据同时保存两份：

```text
data/raw/tushare/tushare_news/
data/raw/tushare/tushare_major_news/
data/raw/tushare/tushare_announcements/
data/warehouse/tushare_news/
data/warehouse/tushare_major_news/
data/warehouse/tushare_announcements/
```

如果 Tushare 账号没有相应资讯接口权限，脚本会记录警告并返回空表，不会中断核心行情同步。

## AkShare

AkShare 封装在 `src/stock/data_source/akshare_client.py`。当前提供：

- 全市场实时行情。
- 指定股票实时行情。单票查询会在全市场接口不可用时，降级使用东财个股信息和盘口接口。
- 资金流。
- 个股新闻。
- 板块数据。

同步示例可在 Python 中调用：

```python
from stock.data_sync.sync_realtime import sync_realtime
sync_realtime(mock=True)
```

指定股票实时行情示例：

```bash
python - <<'PY'
from stock.data_source.akshare_client import AkShareClient
print(AkShareClient(mock=False).realtime_stock("300806.SZ"))
PY
```

## 指标、因子、选股池、信号

```bash
python scripts/run_factor_calc.py --trade-date 20260522 --mock
python scripts/run_signal_scan.py --trade-date 20260522 --mock
python scripts/run_realtime_monitor.py --mock
```

指标优先使用纯 pandas 实现，`pandas-ta` 只是可选增强，不影响主链路运行。

### 短期买入概率排名

按短期持有逻辑扫描 A 股，输出当前买入概率排名 CSV。默认会用 Tushare 历史日线 + AkShare 今日实时快照合成临时日线后计算指标。盘中成交额/成交量会按交易进度折算为全天估计值参与量能评分，同时在 CSV 中保留 `amount_partial`、`volume_partial`、`realtime_progress_ratio` 和 `is_realtime_partial` 供复核：

当前评分会额外输出并使用这些日线量价因子：`ret_5d`、`ret_20d`、`volatility_20d`、`drawdown_20d`、`breakout_20d`、`amount_zscore_20d`。

默认还会抓取 AkShare / 东方财富概念板块成分，并把每只股票所属概念用分号合并到 `concepts` 列。概念缓存路径：

```text
data/cache/concepts/concepts_<end-date>.csv
```

跳过或刷新概念：

```bash
python scripts/rank_buy_probability.py --end-date 20260527 --no-concepts
python scripts/rank_buy_probability.py --end-date 20260527 --refresh-concepts
```

```bash
python scripts/rank_buy_probability.py --mock --top-n 50
python scripts/rank_buy_probability.py --end-date 20260527 --lookback-days 90 --top-n 200
```

默认剔除 ST / *ST 和科创板；如需保留可显式加开关：

```bash
python scripts/rank_buy_probability.py --end-date 20260527 --include-st --include-kcb
```

快速验证或不落盘：

```bash
python scripts/rank_buy_probability.py --mock --dry-run
python scripts/rank_buy_probability.py --end-date 20260527 --lookback-days 60 --max-stocks 100 --top-n 20 --dry-run
```

只使用历史日线、不合并今日实时：

```bash
python scripts/rank_buy_probability.py --end-date 20260527 --lookback-days 90 --top-n 200 --no-realtime
```

默认输出：

```text
data/warehouse/reports/buy_probability_rank_<end-date>.csv
```

## API

```bash
uvicorn stock.api.main:app --host 0.0.0.0 --port 8000
```

主要接口：

- `GET /health`
- `GET /api/stocks`
- `GET /api/stocks/{ts_code}`
- `GET /api/market/daily/{ts_code}`
- `GET /api/market/realtime/{ts_code}`
- `GET /api/signals/today`
- `GET /api/signals/history`
- `GET /api/signals/{ts_code}`
- `GET /api/selected-pool/today`
- `GET /api/selected-pool/{trade_date}`
- `GET /api/tasks`
- `POST /api/strategy/run`
- `POST /api/factor/run`
- `POST /api/signal/scan`
- `POST /api/realtime/qmt/push`
- `POST /api/qmt/heartbeat`

## Streamlit 看板

```bash
streamlit run src/stock/dashboard/streamlit_app.py
```

页面包括：今日信号、明日关注池、个股分析、策略结果、任务日志、QMT bridge 状态。

## 调度器

```bash
python -m stock.scheduler.runner
```

当前 MVP 已接入 15:10 日线同步和盘中每 5 秒 mock 信号扫描。生产前可在 `src/stock/scheduler/runner.py` 中细化交易日判断和完整时间表。

## Windows QMT Bridge

目录：`qmt_bridge_windows/`

Windows 上启动：

```bat
pip install fastapi uvicorn pyyaml requests
python qmt_server.py
```

或双击：

```bat
start_bridge.bat
```

默认 `mock_qmt: true`。真实联调时：

1. Windows 登录国金 QMT 客户端。
2. 安装并验证 `xtquant`。
3. 修改 `qmt_bridge_windows/config.yaml`：`mock_qmt: false`。
4. 修改 `ubuntu_api_base_url` 为 Ubuntu API 地址。
5. 启动 bridge。

Windows 端只读行情和账户，不写策略，不下单。

## 测试

```bash
pytest
```

最终验收命令：

```bash
docker compose up -d
pytest
python scripts/run_daily_sync.py --task stock_basic --mock
python scripts/run_daily_sync.py --task trade_calendar --mock
python scripts/run_daily_sync.py --task daily --trade-date 20260522 --mock
python scripts/run_factor_calc.py --trade-date 20260522 --mock
python scripts/run_signal_scan.py --trade-date 20260522 --mock
python scripts/run_realtime_monitor.py --mock
uvicorn stock.api.main:app --host 0.0.0.0 --port 8000
streamlit run src/stock/dashboard/streamlit_app.py
python -m stock.scheduler.runner
```

## 常见问题

- Tushare 调用失败：确认 `.env` 中 `TUSHARE_TOKEN` 正确，或使用 `--mock` 验证本地链路。
- AkShare 不稳定：系统会记录日志并返回空数据，不会中断主流程。
- TA-Lib 安装困难：本项目第一版不依赖 TA-Lib。

## 后续扩展

- 完整交易日历判断和调度细化。
- QMT 实盘行情字段映射联调。
- 增加公告、行业、概念热度和资金流打分。
- 增加复盘报告和策略参数管理。
- 增加 API 鉴权和部署配置。
