from abc import ABC, abstractmethod

import pandas as pd


class BaseStrategy(ABC):
    name = "base"

    @abstractmethod
    def select(self, df: pd.DataFrame) -> pd.DataFrame:
        raise NotImplementedError
