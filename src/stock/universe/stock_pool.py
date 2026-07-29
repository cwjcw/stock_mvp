import pandas as pd

from stock.common.config import get_settings
from stock.universe.filters import apply_universe_filters


def build_stock_pool(factor_df: pd.DataFrame) -> pd.DataFrame:
    return apply_universe_filters(factor_df, get_settings().universe_yaml)
