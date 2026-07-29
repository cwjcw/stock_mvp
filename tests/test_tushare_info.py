from stock.data_source.tushare_client import TushareClient


def test_tushare_mock_news():
    df = TushareClient(mock=True).news("2026-05-22 09:00:00", "2026-05-22 15:00:00")
    assert not df.empty
    assert {"title", "source", "api"}.issubset(df.columns)


def test_tushare_mock_major_news():
    df = TushareClient(mock=True).major_news("2026-05-22 09:00:00", "2026-05-22 15:00:00")
    assert not df.empty
    assert df["api"].iloc[0] == "major_news"


def test_tushare_mock_announcements():
    df = TushareClient(mock=True).announcements(ann_date="20260522")
    assert not df.empty
    assert {"ts_code", "ann_date", "title"}.issubset(df.columns)
