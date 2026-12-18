"""Public, delayed NSE market snapshots. Imported research records stay separate."""
import csv
import io
import json
import logging
import math
import sqlite3
import threading
import time
from contextlib import closing
from datetime import date, datetime, timedelta, timezone

import requests

ROOT = 'https://raw.githubusercontent.com/SandeepMandhan/ekdost-nse-data/main/'
IST = timezone(timedelta(hours=5, minutes=30))
MONTHS = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()


def download(path):
    with requests.get(ROOT + path, timeout=(5, 15), stream=True) as response:
        response.raise_for_status()
        content = bytearray()
        for part in response.iter_content(65536):
            content.extend(part)
            if len(content) > 4_000_000:
                raise ValueError('Unexpected file size')
    return content.decode('utf-8-sig')


def parse_prices(text, day, industries):
    rows = []
    seen = set()
    expected = f'{day.day:02}-{MONTHS[day.month-1]}-{day.year}'
    for item in csv.DictReader(io.StringIO(text), skipinitialspace=True, strict=True):
        if item['SERIES'] != 'EQ':
            continue
        symbol = item['SYMBOL'].strip()
        if item['DATE1'].lower() != expected.lower() or not symbol or symbol in seen:
            raise ValueError('Inconsistent trading date or duplicate symbol')
        seen.add(symbol)
        close, prev, opening, high, low = (
            float(item[key]) for key in ('CLOSE_PRICE','PREV_CLOSE','OPEN_PRICE','HIGH_PRICE','LOW_PRICE')
        )
        volume = int(item['TTL_TRD_QNTY'])
        if not all(math.isfinite(v) and 0 <= v < 1e12 for v in (close, prev, opening, high, low)):
            raise ValueError('Invalid price')
        if not close or volume <= 0:
            continue
        rows.append(dict(symbol=symbol, industry=industries.get(symbol), close=close,
                         previous=prev, open=opening, high=high, low=low, volume=volume,
                         change=round((close-prev)*100/prev, 4) if prev else None))
    return rows


def fetch_snapshot(previous):
    day = date.fromisoformat(json.loads(download('meta/latest.json'))['date'])
    if day > datetime.now(IST).date() or (previous and day.isoformat() < previous):
        raise ValueError('Unexpected report date')
    if previous == day.isoformat():
        return None
    prices = download(f'bhav/sec_bhavdata_full_{day:%d%m%Y}.csv')
    try:
        industries = {r['symbol']: r['industry'] for r in
                      csv.DictReader(io.StringIO(download('meta/industry.csv')))}
    except (requests.RequestException, ValueError, KeyError, csv.Error):
        industries = {}
    rows = parse_prices(prices, day, industries)
    if len(rows) < 1000:
        raise ValueError('Daily report appears incomplete')
    return day.isoformat(), rows


class MarketFeed:
    def __init__(self, path):
        self.path = path
        self.lock = threading.Lock()
        self.stop = threading.Event()
        self.last_attempt = 0
        self.error = None
        self.running = False
        with closing(sqlite3.connect(path)) as db:
            db.execute('CREATE TABLE IF NOT EXISTS daily_market (id INTEGER PRIMARY KEY, day TEXT, data TEXT, checked TEXT)')

    def read(self, known=''):
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute('SELECT day, CASE WHEN day != ? THEN data END, checked FROM daily_market WHERE id=1', (known,)).fetchone()
        day, data, checked = row or (None, None, None)
        return dict(day=day, rows=json.loads(data) if data else None, checked=checked,
                    updating=self.running, error=self.error)

    def sync(self):
        with self.lock:
            if self.running or time.time() - self.last_attempt < 60:
                return
            self.running = True
            self.last_attempt = time.time()
        try:
            snapshot = fetch_snapshot(self.read('')['day'])
            checked = datetime.now(IST).isoformat(timespec='seconds')
            with closing(sqlite3.connect(self.path)) as db, db:
                if snapshot:
                    day, rows = snapshot
                    db.execute('INSERT OR REPLACE INTO daily_market VALUES (1,?,?,?)',
                               (day, json.dumps(rows, allow_nan=False), checked))
                else:
                    db.execute('UPDATE daily_market SET checked=? WHERE id=1', (checked,))
            self.error = None
        except (requests.RequestException, ValueError, KeyError, TypeError, AttributeError, csv.Error, sqlite3.Error) as exc:
            logging.warning('Market refresh failed: %s', exc)
            self.error = 'The public feed could not be refreshed. Retrying automatically in 15 minutes.'
        finally:
            self.running = False

    def run(self):
        while not self.stop.is_set():
            self.sync()
            self.stop.wait(900 if self.error else 3600)
