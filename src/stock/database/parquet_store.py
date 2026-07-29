from __future__ import annotations

from pathlib import Path
from typing import Iterable

import pandas as pd

from stock.common.config import get_settings
from stock.common.logger import get_logger

logger = get_logger(__name__)


class ParquetStore:
    def __init__(self, root: str | Path | None = None):
        self.root = Path(root) if root else get_settings().warehouse_path
        self.root.mkdir(parents=True, exist_ok=True)

    def path(self, dataset: str, **partitions: str) -> Path:
        base = self.root / dataset
        for key, value in partitions.items():
            if value is not None:
                base = base / f"{key}={value}"
        base.mkdir(parents=True, exist_ok=True)
        return base / "data.parquet"

    def write(self, df: pd.DataFrame, dataset: str, mode: str = "overwrite", **partitions: str) -> Path:
        path = self.path(dataset, **partitions)
        if mode == "append" and path.exists():
            old = pd.read_parquet(path)
            df = pd.concat([old, df], ignore_index=True).drop_duplicates()
        df.to_parquet(path, index=False)
        logger.info(f"wrote parquet rows={len(df)} path={path}")
        return path

    def read(self, dataset: str, **partitions: str) -> pd.DataFrame:
        path = self.path(dataset, **partitions)
        if not path.exists():
            return pd.DataFrame()
        return pd.read_parquet(path)

    def read_many(self, dataset: str, pattern: str = "**/*.parquet") -> pd.DataFrame:
        base = self.root / dataset
        files: Iterable[Path] = base.glob(pattern) if base.exists() else []
        frames = [pd.read_parquet(path) for path in files]
        return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
