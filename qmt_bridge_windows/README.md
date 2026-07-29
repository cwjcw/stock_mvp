# Windows QMT Bridge

此目录运行在 Windows 虚拟机中，只负责行情采集、账户读取和推送到 Ubuntu，不包含策略逻辑，不自动下单。

## 启动

1. 安装 Python 3.11。
2. 安装依赖：
   ```bat
   pip install fastapi uvicorn pyyaml requests
   ```
3. 如果要连接真实 QMT，安装并配置国金 QMT 与 `xtquant`，然后把 `config.yaml` 中 `mock_qmt` 改为 `false`。
4. 修改 `ubuntu_api_base_url` 为 Ubuntu FastAPI 地址。
5. 双击 `start_bridge.bat`。

## 接口

- `GET /health`
- `GET /qmt/status`
- `GET /qmt/account`
- `GET /qmt/positions`
- `POST /qmt/subscribe`
- `POST /qmt/unsubscribe`
- `GET /qmt/realtime?codes=000001.SZ,600519.SH`
