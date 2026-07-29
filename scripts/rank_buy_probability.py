from __future__ import annotations

import argparse
import math
import time
from datetime import datetime
from pathlib import Path

import akshare as ak
import pandas as pd
import requests

from stock.common.config import PROJECT_ROOT
from stock.common.network import no_proxy_env
from stock.data_source.tushare_client import TushareClient
from stock.signals.buy_probability_rank import append_realtime_snapshot, filter_universe, rank_latest_buy_probability


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Rank A-share stocks by short-term buy probability.")
    parser.add_argument("--end-date", default=datetime.now().strftime("%Y%m%d"), help="Last calendar date, YYYYMMDD.")
    parser.add_argument("--lookback-days", type=int, default=90, help="Number of open trading days to fetch.")
    parser.add_argument("--max-stocks", type=int, help="Limit stock universe for quick tests.")
    parser.add_argument("--top-n", type=int, default=200, help="Rows to keep in the CSV output.")
    parser.add_argument("--output", help="CSV output path. Defaults to data/warehouse/reports/buy_probability_rank_<date>.csv")
    parser.add_argument("--mock", action="store_true", help="Use mock data source.")
    parser.add_argument("--real", action="store_true", help="Force real data source calls even if MOCK_MODE=true in .env.")
    parser.add_argument("--dry-run", action="store_true", help="Print preview without writing CSV.")
    parser.add_argument("--no-realtime", action="store_true", help="Do not append today's AkShare realtime snapshot.")
    parser.add_argument("--no-concepts", action="store_true", help="Do not fetch and merge AkShare concept memberships.")
    parser.add_argument("--refresh-concepts", action="store_true", help="Refresh concept cache even if it already exists.")
    parser.add_argument("--include-st", action="store_true", help="Include ST and *ST stocks. Excluded by default.")
    parser.add_argument("--include-kcb", action="store_true", help="Include STAR Market stocks. Excluded by default.")
    return parser.parse_args()


def recent_open_dates(client: TushareClient, end_date: str, lookback_days: int) -> list[str]:
    calendar = client.trade_calendar(start_date="20200101", end_date=end_date)
    if calendar.empty:
        return []
    open_days = calendar[calendar["is_open"]].sort_values("cal_date")["cal_date"].tail(lookback_days)
    return open_days.astype(str).tolist()


def fetch_history_by_trade_date(client: TushareClient, dates: list[str], ts_codes: set[str] | None = None) -> pd.DataFrame:
    frames = []
    for trade_date in dates:
        df = client.daily(trade_date=trade_date)
        if ts_codes and not df.empty:
            df = df[df["ts_code"].isin(ts_codes)]
        if not df.empty:
            frames.append(df)
        print(f"fetched daily trade_date={trade_date} rows={len(df)}")
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def to_ts_code(symbol: str) -> str:
    code = str(symbol).split(".")[0].zfill(6)
    if code.startswith(("4", "8", "9")):
        suffix = ".BJ"
    elif code.startswith("6"):
        suffix = ".SH"
    else:
        suffix = ".SZ"
    return f"{code}{suffix}"


def eastmoney_realtime_raw(page_size: int = 100, retries: int = 3) -> pd.DataFrame:
    hosts = ["https://82.push2.eastmoney.com", "https://push2.eastmoney.com"]
    params = {
        "pz": page_size,
        "po": 1,
        "np": 1,
        "ut": "bd1d9ddb04089700cf9c27f6f7426281",
        "fltt": 2,
        "invt": 2,
        "fid": "f12",
        "fs": "m:0 t:6,m:0 t:80,m:1 t:2,m:1 t:23,m:0 t:81 s:2048",
        "fields": "f2,f3,f5,f6,f12,f14,f15,f16,f17,f18",
    }

    def fetch_page(page: int) -> tuple[int, list[dict], Exception | None]:
        last_error = None
        for attempt in range(retries):
            for host in hosts:
                try:
                    with no_proxy_env():
                        session = requests.Session()
                        session.trust_env = False
                        response = session.get(
                            f"{host}/api/qt/clist/get",
                            params=params | {"pn": page},
                            timeout=10,
                        )
                    response.raise_for_status()
                    payload = response.json().get("data") or {}
                    return int(payload.get("total") or 0), payload.get("diff") or [], None
                except Exception as exc:
                    last_error = exc
            time.sleep(0.3 * (attempt + 1))
        return 0, [], last_error

    total, first, error = fetch_page(1)
    if not first:
        raise RuntimeError(f"eastmoney realtime page=1 failed: {error}")
    pages = max(1, math.ceil(total / page_size))
    rows = list(first)
    failed_pages = []
    for page in range(2, pages + 1):
        _, page_rows, error = fetch_page(page)
        if error is not None:
            failed_pages.append(page)
            print(f"realtime page skipped page={page}/{pages} error={error}")
            continue
        rows.extend(page_rows)
        print(f"fetched realtime page={page}/{pages} rows={len(page_rows)}")
    if failed_pages:
        print(f"realtime snapshot partial failed_pages={failed_pages}")
    return pd.DataFrame(rows)


def eastmoney_paginated_raw(
    url: str,
    params: dict,
    page_size: int = 100,
    retries: int = 3,
    skip_failed_pages: bool = True,
) -> pd.DataFrame:
    def fetch_page(page: int) -> tuple[int, list[dict], Exception | None]:
        last_error = None
        for attempt in range(retries):
            try:
                with no_proxy_env():
                    session = requests.Session()
                    session.trust_env = False
                    response = session.get(url, params=params | {"pn": page, "pz": page_size}, timeout=10)
                response.raise_for_status()
                payload = response.json().get("data") or {}
                return int(payload.get("total") or 0), payload.get("diff") or [], None
            except Exception as exc:
                last_error = exc
                time.sleep(0.3 * (attempt + 1))
        return 0, [], last_error

    total, first, error = fetch_page(1)
    if not first:
        raise RuntimeError(f"eastmoney page=1 failed: {error}")
    pages = max(1, math.ceil(total / page_size))
    rows = list(first)
    failed_pages = []
    for page in range(2, pages + 1):
        _, page_rows, page_error = fetch_page(page)
        if page_error is not None:
            failed_pages.append(page)
            print(f"eastmoney page skipped page={page}/{pages} error={page_error}")
            if not skip_failed_pages:
                raise RuntimeError(f"eastmoney page={page} failed: {page_error}")
            continue
        rows.extend(page_rows)
    if failed_pages:
        print(f"eastmoney partial failed_pages={failed_pages}")
    return pd.DataFrame(rows)


def fetch_concept_boards() -> pd.DataFrame:
    raw = eastmoney_paginated_raw(
        "https://79.push2.eastmoney.com/api/qt/clist/get",
        {
            "po": 1,
            "np": 1,
            "ut": "bd1d9ddb04089700cf9c27f6f7426281",
            "fltt": 2,
            "invt": 2,
            "fid": "f12",
            "fs": "m:90 t:3 f:!50",
            "fields": "f12,f14",
        },
    )
    if raw.empty:
        return pd.DataFrame(columns=["concept_code", "concept_name"])
    return raw.rename(columns={"f12": "concept_code", "f14": "concept_name"})[["concept_code", "concept_name"]].dropna()


def fetch_concept_members(concept_code: str) -> pd.DataFrame:
    raw = eastmoney_paginated_raw(
        "https://29.push2.eastmoney.com/api/qt/clist/get",
        {
            "po": 1,
            "np": 1,
            "ut": "bd1d9ddb04089700cf9c27f6f7426281",
            "fltt": 2,
            "invt": 2,
            "fid": "f12",
            "fs": f"b:{concept_code} f:!50",
            "fields": "f12,f14",
        },
    )
    if raw.empty:
        return pd.DataFrame(columns=["symbol", "stock_name"])
    return raw.rename(columns={"f12": "symbol", "f14": "stock_name"})[["symbol", "stock_name"]].dropna()


def concept_cache_path(end_date: str) -> Path:
    return PROJECT_ROOT / "data" / "cache" / "concepts" / f"concepts_{end_date}.csv"


def build_concept_membership(end_date: str, refresh: bool = False) -> pd.DataFrame:
    cache_path = concept_cache_path(end_date)
    if cache_path.exists() and not refresh:
        return pd.read_csv(cache_path)

    boards = fetch_concept_boards()
    rows = []
    for idx, board in boards.iterrows():
        concept_code = str(board["concept_code"])
        concept_name = str(board["concept_name"])
        try:
            members = fetch_concept_members(concept_code)
        except Exception as exc:
            print(f"concept skipped {concept_name} {concept_code}: {exc}")
            continue
        for _, member in members.iterrows():
            rows.append({"ts_code": to_ts_code(member["symbol"]), "concept": concept_name})
        print(f"fetched concept {idx + 1}/{len(boards)} {concept_name} rows={len(members)}")

    if not rows:
        return pd.DataFrame(columns=["ts_code", "concepts"])

    concepts = (
        pd.DataFrame(rows)
        .drop_duplicates()
        .sort_values(["ts_code", "concept"])
        .groupby("ts_code")["concept"]
        .apply(lambda values: ";".join(values))
        .reset_index(name="concepts")
    )
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    concepts.to_csv(cache_path, index=False, encoding="utf-8-sig")
    print(f"wrote concept cache path={cache_path} rows={len(concepts)}")
    return concepts


def trading_progress_ratio(now: datetime | None = None) -> float:
    current = now or datetime.now()
    minutes = current.hour * 60 + current.minute
    morning_start = 9 * 60 + 30
    morning_end = 11 * 60 + 30
    afternoon_start = 13 * 60
    afternoon_end = 15 * 60
    total_minutes = (morning_end - morning_start) + (afternoon_end - afternoon_start)
    if minutes <= morning_start:
        elapsed = 0
    elif minutes <= morning_end:
        elapsed = minutes - morning_start
    elif minutes <= afternoon_start:
        elapsed = morning_end - morning_start
    elif minutes <= afternoon_end:
        elapsed = (morning_end - morning_start) + (minutes - afternoon_start)
    else:
        elapsed = total_minutes
    return max(0.05, min(1.0, elapsed / total_minutes))


def normalize_realtime_snapshot(raw: pd.DataFrame, trade_date: str, asof: datetime | None = None) -> pd.DataFrame:
    if raw.empty:
        return pd.DataFrame()
    if {"f12", "f2", "f3", "f5", "f6", "f15", "f16", "f17", "f18"}.issubset(raw.columns):
        df = raw.rename(
            columns={
                "f12": "symbol",
                "f17": "open",
                "f15": "high",
                "f16": "low",
                "f2": "close",
                "f18": "pre_close",
                "f3": "pct_chg",
                "f5": "volume",
                "f6": "amount",
            }
        )
    else:
        df = raw.rename(
            columns={
                "代码": "symbol",
                "开盘": "open",
                "最高": "high",
                "最低": "low",
                "最新价": "close",
                "昨收": "pre_close",
                "涨跌幅": "pct_chg",
                "成交量": "volume",
                "成交额": "amount",
            }
        )
    try:
        df = df.copy()
    except Exception:
        return pd.DataFrame()
    required = ["symbol", "open", "high", "low", "close", "pre_close", "pct_chg", "volume", "amount"]
    missing = [col for col in required if col not in df.columns]
    if missing:
        print(f"realtime snapshot missing columns={missing}")
        return pd.DataFrame()

    out = df[required].copy()
    out["symbol"] = out["symbol"].astype(str).str.zfill(6)
    out["ts_code"] = out["symbol"].map(to_ts_code)
    out["trade_date"] = trade_date
    out["datetime"] = pd.to_datetime(trade_date)
    for col in ["open", "high", "low", "close", "pre_close", "pct_chg", "volume", "amount"]:
        out[col] = pd.to_numeric(out[col], errors="coerce")
    out["price"] = out["close"]
    out["amount"] = out["amount"] / 1000.0
    out["amount_partial"] = out["amount"]
    out["volume_partial"] = out["volume"]
    progress = trading_progress_ratio(asof)
    out["realtime_progress_ratio"] = progress
    out["is_realtime_partial"] = progress < 1.0
    out["amount"] = out["amount"] / progress
    out["volume"] = out["volume"] / progress
    out["turnover_rate"] = None
    out["source"] = "akshare_realtime"
    return out[
        [
            "ts_code",
            "trade_date",
            "datetime",
            "open",
            "high",
            "low",
            "close",
            "pre_close",
            "price",
            "volume",
            "amount",
            "amount_partial",
            "volume_partial",
            "realtime_progress_ratio",
            "is_realtime_partial",
            "turnover_rate",
            "pct_chg",
            "source",
        ]
    ].dropna(subset=["close"])


def fetch_realtime_snapshot(trade_date: str, mock: bool = False) -> pd.DataFrame:
    if mock:
        return pd.DataFrame()
    try:
        raw = eastmoney_realtime_raw()
        return normalize_realtime_snapshot(raw, trade_date)
    except Exception as direct_exc:
        print(f"direct realtime snapshot unavailable: {direct_exc}")
    try:
        try:
            with no_proxy_env():
                raw = ak.stock_zh_a_spot_em()
        except Exception:
            raw = ak.stock_zh_a_spot_em()
        return normalize_realtime_snapshot(raw, trade_date)
    except Exception as exc:
        print(f"akshare realtime snapshot unavailable: {exc}")
        return pd.DataFrame()


def default_output_path(end_date: str) -> Path:
    return PROJECT_ROOT / "data" / "warehouse" / "reports" / f"buy_probability_rank_{end_date}.csv"


def main() -> None:
    args = parse_args()
    mock_mode = False if args.real else (True if args.mock else None)
    client = TushareClient(mock=mock_mode)

    stock_basic = filter_universe(client.stock_basic(), include_st=args.include_st, include_kcb=args.include_kcb)
    if not args.no_concepts and not stock_basic.empty:
        try:
            concepts = build_concept_membership(args.end_date, refresh=args.refresh_concepts)
            stock_basic = stock_basic.merge(concepts, on="ts_code", how="left")
        except Exception as exc:
            print(f"concept membership unavailable: {exc}")
    if args.max_stocks and not stock_basic.empty:
        stock_basic = stock_basic.head(args.max_stocks).copy()
    ts_codes = set(stock_basic["ts_code"]) if not stock_basic.empty and "ts_code" in stock_basic else None

    dates = recent_open_dates(client, args.end_date, args.lookback_days)
    if not dates:
        raise SystemExit("No open trading dates found.")

    history = fetch_history_by_trade_date(client, dates, ts_codes=ts_codes)
    if not args.no_realtime:
        realtime = fetch_realtime_snapshot(args.end_date, mock=bool(mock_mode))
        print(f"fetched realtime trade_date={args.end_date} rows={len(realtime)}")
        history = append_realtime_snapshot(history, realtime, ts_codes=ts_codes)
    ranking = rank_latest_buy_probability(history, stock_basic=stock_basic)
    if args.top_n:
        ranking = ranking.head(args.top_n)

    print(ranking.head(min(len(ranking), 20)).to_string(index=False))
    print(f"ranked rows={len(ranking)} latest_date={ranking['trade_date'].max() if not ranking.empty else None}")

    output_path = Path(args.output) if args.output else default_output_path(args.end_date)
    if args.dry_run:
        print(f"dry-run: skipped writing CSV path={output_path}")
        return

    output_path.parent.mkdir(parents=True, exist_ok=True)
    ranking.to_csv(output_path, index=False, encoding="utf-8-sig")
    print(f"wrote csv path={output_path}")


if __name__ == "__main__":
    main()
