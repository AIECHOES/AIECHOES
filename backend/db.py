import hashlib
import os
import secrets
import sqlite3
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "echoes.db")


def _conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def init():
    with _conn() as c:
        c.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                pw_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'editor',
                created_at TEXT
            );
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                scheme_slug TEXT NOT NULL,
                language TEXT NOT NULL DEFAULT 'en',
                created_by INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'draft',
                post_text TEXT DEFAULT '',
                poster_title TEXT DEFAULT '',
                poster_points TEXT DEFAULT '[]',
                slides TEXT DEFAULT '[]',
                hashtags TEXT DEFAULT '[]',
                disclaimer TEXT DEFAULT '',
                image_file TEXT DEFAULT '',
                video_file TEXT DEFAULT '',
                reviewer TEXT DEFAULT '',
                review_note TEXT DEFAULT '',
                post_log TEXT DEFAULT '[]',
                created_at TEXT,
                updated_at TEXT
            );
            CREATE TABLE IF NOT EXISTS help_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                applicant_id INTEGER NOT NULL,
                scheme_slug TEXT NOT NULL,
                district TEXT DEFAULT '',
                note TEXT DEFAULT '',
                status TEXT NOT NULL DEFAULT 'new',
                guide_id INTEGER,
                fee INTEGER DEFAULT 0,
                guide_share INTEGER DEFAULT 0,
                platform_share INTEGER DEFAULT 0,
                fee_received INTEGER DEFAULT 0,
                guide_paid INTEGER DEFAULT 0,
                created_at TEXT, assigned_at TEXT, completed_at TEXT, updated_at TEXT
            );
            """
        )
        # add new user columns to an existing database
        have = {r["name"] for r in c.execute("pragma table_info(users)")}
        for name, ddl in [("full_name", "TEXT DEFAULT ''"), ("phone", "TEXT DEFAULT ''"),
                          ("district", "TEXT DEFAULT ''"), ("languages", "TEXT DEFAULT ''"),
                          ("experience", "TEXT DEFAULT ''"), ("approved", "INTEGER DEFAULT 1"),
                          ("consent_at", "TEXT DEFAULT ''")]:
            if name not in have:
                c.execute(f"ALTER TABLE users ADD COLUMN {name} {ddl}")


def q(sql, args=()):
    with _conn() as c:
        return c.execute(sql, args).fetchall()


def one(sql, args=()):
    with _conn() as c:
        return c.execute(sql, args).fetchone()


def run(sql, args=()):
    with _conn() as c:
        cur = c.execute(sql, args)
        return cur.lastrowid


def hash_pw(pw: str) -> str:
    salt = secrets.token_hex(16)
    h = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 200_000).hex()
    return f"{salt}${h}"


def check_pw(pw: str, stored: str) -> bool:
    salt, h = stored.split("$")
    test = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 200_000).hex()
    return secrets.compare_digest(test, h)
