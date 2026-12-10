
import sqlite3

import os
DATABASE = os.environ.get("DATABASE_PATH", "repairs.db")


def get_connection():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    connection = get_connection()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS repairs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            rider TEXT NOT NULL,
            bike_type TEXT NOT NULL,
            problem TEXT NOT NULL,
            preferred_day TEXT,
            status TEXT NOT NULL DEFAULT 'Pending review'
        )
    """)

    connection.commit()
    connection.close()

def migrate():
    init_db()
    with get_connection() as db:
        db.execute('CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL, password TEXT NOT NULL, role TEXT NOT NULL)')
        cols={r['name'] for r in db.execute('PRAGMA table_info(repairs)')}
        for name, typ in [('user_id','INTEGER'),('service','TEXT'),('estimate','INTEGER'),('tracking','TEXT'),('photo','BLOB'),('created','TEXT'),('payment_method','TEXT'),('paid_amount','INTEGER'),('paid_date','TEXT'),('preferred_payment','TEXT')]:
            if name not in cols: db.execute(f'ALTER TABLE repairs ADD COLUMN {name} {typ}')
        db.execute('CREATE UNIQUE INDEX IF NOT EXISTS tracking_unique ON repairs(tracking)')
        # Every status change gets a row, so staff can see who changed what and when.
        db.execute('''CREATE TABLE IF NOT EXISTS status_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            repair_id INTEGER NOT NULL REFERENCES repairs(id),
            from_status TEXT,
            to_status TEXT NOT NULL,
            changed_by INTEGER REFERENCES users(id),
            changed_at TEXT NOT NULL DEFAULT (datetime('now'))
        )''')
