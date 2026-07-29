class StockError(Exception):
    """Base exception for this project."""


class ConfigError(StockError):
    """Configuration is invalid or missing."""


class DataSourceError(StockError):
    """External data source call failed."""


class DatabaseError(StockError):
    """Database operation failed."""
