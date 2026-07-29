from stock.database.models import SelectedPool, StockBasic


def test_models_have_tables():
    assert StockBasic.__tablename__ == "stock_basic"
    assert SelectedPool.__tablename__ == "selected_pool"
