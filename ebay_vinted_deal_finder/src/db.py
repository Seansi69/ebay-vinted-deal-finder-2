import sqlite3
from pathlib import Path
import pandas as pd
DB = Path(__file__).resolve().parent.parent / "deals.db"

def connect():
    return sqlite3.connect(DB)

def init_db():
    with connect() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS listings (
            item_id TEXT PRIMARY KEY, matched_category TEXT, title TEXT, ebay_price REAL,
            postage REAL, currency TEXT, condition TEXT, seller TEXT, item_url TEXT,
            image_url TEXT, listing_date TEXT, scanned_at TEXT, authenticity_flag INTEGER DEFAULT 0
        )""")
        c.execute("""CREATE TABLE IF NOT EXISTS scans (
            id INTEGER PRIMARY KEY AUTOINCREMENT, scanned_at TEXT, listings_found INTEGER
        )""")

def upsert_listings(items):
    if not items: return
    with connect() as c:
        c.executemany("""INSERT INTO listings VALUES (
        :item_id,:matched_category,:title,:ebay_price,:postage,:currency,:condition,:seller,
        :item_url,:image_url,:listing_date,:scanned_at,:authenticity_flag)
        ON CONFLICT(item_id) DO UPDATE SET ebay_price=excluded.ebay_price,
        postage=excluded.postage, scanned_at=excluded.scanned_at""", items)

def load_listings():
    with connect() as c: return pd.read_sql_query("SELECT * FROM listings ORDER BY scanned_at DESC", c)

def record_scan(count):
    from datetime import datetime, timezone
    with connect() as c:
        c.execute("INSERT INTO scans(scanned_at,listings_found) VALUES (?,?)",
                  (datetime.now(timezone.utc).isoformat(), count))
