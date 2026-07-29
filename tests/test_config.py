from stock.common.config import get_settings


def test_settings_loads():
    settings = get_settings()
    assert settings.warehouse_path.name == "warehouse"
