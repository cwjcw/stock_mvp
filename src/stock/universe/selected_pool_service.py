from __future__ import annotations

import pandas as pd

from stock.database.parquet_store import ParquetStore

SELECTED_POOL_COLUMNS = [
    "trade_date",
    "ts_code",
    "name",
    "total_score",
    "rank_no",
    "strategy_tags",
    "reason",
    "watch_price",
    "stop_loss_price",
    "invalid_price",
]


def load_selected_pool(trade_date: str) -> pd.DataFrame:
    return ParquetStore().read("selected_pool", trade_date=trade_date)


def available_selected_pool_dates() -> list[str]:
    df = ParquetStore().read_many("selected_pool")
    if df.empty or "trade_date" not in df.columns:
        return []
    return sorted(df["trade_date"].astype(str).dropna().unique(), reverse=True)


def lookup_stock(ts_code: str) -> dict:
    ts_code = ts_code.strip().upper()
    df = ParquetStore().read_many("stock_basic")
    if not df.empty and "ts_code" in df:
        rows = df[df["ts_code"].astype(str).str.upper() == ts_code]
        if not rows.empty:
            name = rows.iloc[0].get("name")
            return {"ts_code": ts_code, "name": name or ts_code}
    return {"ts_code": ts_code, "name": ts_code}


def normalize_selected_pool(df: pd.DataFrame, trade_date: str) -> pd.DataFrame:
    out = df.copy()
    if out.empty:
        return pd.DataFrame(columns=SELECTED_POOL_COLUMNS)
    out["trade_date"] = trade_date
    out["ts_code"] = out["ts_code"].astype(str).str.strip().str.upper()
    out = out[out["ts_code"] != ""].drop_duplicates("ts_code", keep="last").copy()
    out["name"] = out.get("name", out["ts_code"]).fillna(out["ts_code"])
    out["total_score"] = pd.to_numeric(out.get("total_score", 0), errors="coerce").fillna(0.0)
    out["watch_price"] = pd.to_numeric(out.get("watch_price"), errors="coerce")
    out["stop_loss_price"] = pd.to_numeric(out.get("stop_loss_price"), errors="coerce")
    out["invalid_price"] = pd.to_numeric(out.get("invalid_price"), errors="coerce")
    out["reason"] = out.get("reason", "").fillna("")

    def normalize_tags(value):
        if isinstance(value, list):
            return value
        if pd.isna(value) or value == "":
            return ["manual"]
        return [tag.strip() for tag in str(value).split(",") if tag.strip()]

    out["strategy_tags"] = out.get("strategy_tags", "manual").apply(normalize_tags)
    out = out.sort_values(["rank_no", "total_score"], ascending=[True, False], na_position="last").reset_index(drop=True)
    out["rank_no"] = range(1, len(out) + 1)
    return out.reindex(columns=SELECTED_POOL_COLUMNS)


def save_selected_pool(df: pd.DataFrame, trade_date: str) -> pd.DataFrame:
    out = normalize_selected_pool(df, trade_date)
    ParquetStore().write(out, "selected_pool", trade_date=trade_date)
    return out


def add_stock_to_selected_pool(
    trade_date: str,
    ts_code: str,
    watch_price: float,
    stop_loss_price: float | None = None,
    invalid_price: float | None = None,
    reason: str = "手动加入关注池",
) -> pd.DataFrame:
    stock = lookup_stock(ts_code)
    current = load_selected_pool(trade_date)
    row = {
        "trade_date": trade_date,
        "ts_code": stock["ts_code"],
        "name": stock["name"],
        "total_score": 0.0,
        "rank_no": len(current) + 1,
        "strategy_tags": ["manual"],
        "reason": reason,
        "watch_price": watch_price,
        "stop_loss_price": stop_loss_price if stop_loss_price is not None else watch_price * 0.94,
        "invalid_price": invalid_price if invalid_price is not None else watch_price * 0.92,
    }
    updated = pd.concat([current, pd.DataFrame([row])], ignore_index=True)
    return save_selected_pool(updated, trade_date)


def remove_stocks_from_selected_pool(trade_date: str, ts_codes: list[str]) -> pd.DataFrame:
    current = load_selected_pool(trade_date)
    if current.empty:
        return current
    remove_set = {code.strip().upper() for code in ts_codes}
    updated = current[~current["ts_code"].astype(str).str.upper().isin(remove_set)].copy()
    return save_selected_pool(updated, trade_date)
