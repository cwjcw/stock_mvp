from datetime import datetime

import pandas as pd


def apply_universe_filters(df: pd.DataFrame, config: dict | None = None) -> pd.DataFrame:
    cfg = (config or {}).get("filters", config or {})
    out = df.copy()
    if cfg.get("exclude_st", True) and "name" in out:
        out = out[~out["name"].fillna("").str.contains("ST")]
    if cfg.get("exclude_bj", True):
        out = out[~out["ts_code"].str.endswith(".BJ")]
    if "close" in out:
        out = out[out["close"].between(cfg.get("min_price", 0), cfg.get("max_price", 99999))]
    if cfg.get("industry_blacklist") and "industry" in out:
        out = out[~out["industry"].isin(cfg["industry_blacklist"])]
    if "list_date" in out and cfg.get("min_listing_days"):
        today = datetime.now()
        listed = pd.to_datetime(out["list_date"], errors="coerce")
        out = out[(today - listed).dt.days >= cfg["min_listing_days"]]
    return out
