import pandas as pd

from stock.common.config import get_settings
from stock.strategies.base import BaseStrategy


class MultiFactorScoreStrategy(BaseStrategy):
    name = "multi_factor_score"

    def select(self, df: pd.DataFrame) -> pd.DataFrame:
        cfg = get_settings().strategy_yaml.get("selected_pool", {})
        out = df[df["risk_score"] <= cfg.get("max_risk_score", 70)].copy()
        out = out[out["total_score"] >= cfg.get("min_total_score", 55)]
        out = out.sort_values("total_score", ascending=False).head(cfg.get("top_n", 100))
        out["strategy_tag"] = self.name
        out["strategy_reason"] = "多因子评分靠前且风险分未超过阈值"
        return out
