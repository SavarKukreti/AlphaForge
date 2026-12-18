from datetime import date
import pytest
import market

HEADER = 'SYMBOL, SERIES, DATE1, PREV_CLOSE, OPEN_PRICE, HIGH_PRICE, LOW_PRICE, CLOSE_PRICE, TTL_TRD_QNTY\n'
ROW = 'ABC, EQ, 12-Jun-2025, 100, 101, 108, 99, 105, 9000\n'
DAY = date(2025, 6, 12)


def test_market_parse():
    rows = market.parse_prices(HEADER + ROW + ROW.replace('EQ', 'BE'), DAY, {'ABC': 'Energy'})
    assert len(rows) == 1
    assert rows[0]['change'] == 5 and rows[0]['industry'] == 'Energy'
    assert rows[0]['close'] == 105 and rows[0]['volume'] == 9000


@pytest.mark.parametrize('bad', [ROW + ROW, ROW.replace('Jun', 'May'), ROW.replace('105', 'NaN')])
def test_inconsistent_report(bad):
    with pytest.raises(ValueError):
        market.parse_prices(HEADER + bad, DAY, {})


def test_market_cache_and_failures(tmp_path, monkeypatch):
    path = tmp_path / 'market.db'
    rows = market.parse_prices(HEADER + ROW, DAY, {})
    monkeypatch.setattr(market, 'fetch_snapshot', lambda previous: (DAY.isoformat(), rows))
    feed = market.MarketFeed(path)
    feed.sync()
    assert feed.read()['rows'] == rows
    assert feed.read(DAY.isoformat())['rows'] is None
    feed = market.MarketFeed(path)
    def offline(previous):
        assert previous == DAY.isoformat()
        raise market.requests.Timeout()
    monkeypatch.setattr(market, 'fetch_snapshot', offline)
    feed.sync()
    assert feed.read()['error']
    assert feed.read()['rows'] == rows


def test_no_repeat_download_or_older_report(monkeypatch):
    monkeypatch.setattr(market, 'download', lambda path: '{"date":"2025-06-12"}')
    assert market.fetch_snapshot('2025-06-12') is None
    with pytest.raises(ValueError):
        market.fetch_snapshot('2025-06-13')
