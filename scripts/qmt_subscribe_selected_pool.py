import argparse

import requests

from stock.common.config import get_settings
from stock.database.parquet_store import ParquetStore


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--trade-date", required=True)
    parser.add_argument("--host")
    parser.add_argument("--port", type=int)
    parser.add_argument("--codes")
    args = parser.parse_args()

    settings = get_settings()
    host = args.host or settings.qmt_windows_host
    port = args.port or settings.qmt_windows_port
    base_url = f"http://{host}:{port}"

    if args.codes:
        codes = [code.strip().upper() for code in args.codes.split(",") if code.strip()]
    else:
        df = ParquetStore().read("selected_pool", trade_date=args.trade_date)
        if df.empty:
            raise SystemExit(f"selected_pool empty for trade_date={args.trade_date}")
        codes = df["ts_code"].astype(str).str.upper().dropna().unique().tolist()

    resp = requests.post(f"{base_url}/qmt/subscribe", json={"codes": codes}, timeout=10)
    resp.raise_for_status()
    print(resp.json())
    print(f"subscribed {len(codes)} codes to {base_url}")


if __name__ == "__main__":
    main()
