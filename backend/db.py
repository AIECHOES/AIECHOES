import hashlib
import os
import secrets
import sqlite3
from datetime import datetime

DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "echoes.db")


class _DictRow(dict):
    """Small dict row that supports sqlite-style integer/string key access."""

    def __getitem__(self, key):
        if isinstance(key, int):
            return list(self.values())[key]
        return super().__getitem__(key)


class _SQLiteCursor:
    def __init__(self, cursor):
        self.cursor = cursor

    def fetchone(self):
        row = self.cursor.fetchone()
        return _DictRow(row) if row else None

    def fetchall(self):
        return [_DictRow(row) for row in self.cursor.fetchall()]

    def __iter__(self):
        return iter(self.fetchall())


class _SQLiteConnection:
    def __init__(self):
        self.connection = sqlite3.connect(DB_PATH)
        self.connection.row_factory = sqlite3.Row

    def execute(self, sql, args=()):
        return _SQLiteCursor(self.connection.execute(sql, args))

    def executescript(self, sql):
        self.connection.executescript(sql)

    def close(self):
        self.connection.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        if exc_type:
            self.connection.rollback()
        else:
            self.connection.commit()
        self.connection.close()


def _postgres():
    import psycopg

    url = DATABASE_URL
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    return psycopg.connect(url)


def _prepare_sql(sql):
    if not DATABASE_URL:
        return sql
    return sql.replace("?", "%s")


def _rows_cursor(cursor):
    descriptions = [column.name for column in cursor.description] if cursor.description else []

    class CursorAdapter:
        def fetchone(self):
            row = cursor.fetchone()
            return _DictRow(dict(zip(descriptions, row))) if row else None

        def fetchall(self):
            return [_DictRow(dict(zip(descriptions, row))) for row in cursor.fetchall()]

        def __iter__(self):
            return iter(self.fetchall())

    return CursorAdapter()


def _conn():
    if DATABASE_URL:
        return _postgres()
    return _SQLiteConnection()


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def init():
    if DATABASE_URL:
        with _conn() as c:
            with c.cursor() as cur:
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS users (
                        id SERIAL PRIMARY KEY,
                        username TEXT UNIQUE NOT NULL,
                        pw_hash TEXT NOT NULL,
                        role TEXT NOT NULL DEFAULT 'editor',
                        created_at TEXT,
                        full_name TEXT DEFAULT '',
                        phone TEXT DEFAULT '',
                        district TEXT DEFAULT '',
                        languages TEXT DEFAULT '',
                        experience TEXT DEFAULT '',
                        approved INTEGER DEFAULT 1,
                        consent_at TEXT DEFAULT ''
                    );
                    CREATE TABLE IF NOT EXISTS items (
                        id SERIAL PRIMARY KEY,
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
                        id SERIAL PRIMARY KEY,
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
                        created_at TEXT,
                        assigned_at TEXT,
                        completed_at TEXT,
                        updated_at TEXT
                    );
                """)
        return

    with _SQLiteConnection() as c:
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
        have = {r["name"] for r in c.connection.execute("pragma table_info(users)").fetchall()}
        for name, ddl in [("full_name", "TEXT DEFAULT ''"), ("phone", "TEXT DEFAULT ''"),
                          ("district", "TEXT DEFAULT ''"), ("languages", "TEXT DEFAULT ''"),
                          ("experience", "TEXT DEFAULT ''"), ("approved", "INTEGER DEFAULT 1"),
                          ("consent_at", "TEXT DEFAULT ''")]:
            if name not in have:
                c.connection.execute(f"ALTER TABLE users ADD COLUMN {name} {ddl}")


def q(sql, args=()):
    sql = _prepare_sql(sql)
    with _conn() as c:
        if DATABASE_URL:
            with c.cursor() as cur:
                cur.execute(sql, args)
                return _rows_cursor(cur).fetchall()
        cursor = c.execute(sql, args)
        return cursor.fetchall()


def one(sql, args=()):
    sql = _prepare_sql(sql)
    with _conn() as c:
        if DATABASE_URL:
            with c.cursor() as cur:
                cur.execute(sql, args)
                return _rows_cursor(cur).fetchone()
        return c.execute(sql, args).fetchone()


def run(sql, args=()):
    sql = _prepare_sql(sql)
    with _conn() as c:
        if DATABASE_URL:
            with c.cursor() as cur:
                if sql.strip().upper().startswith("INSERT"):
                    sql = sql.rstrip().rstrip(";") + " RETURNING id"
                cur.execute(sql, args)
                row = cur.fetchone() if sql.strip().upper().startswith(("INSERT", "UPDATE")) else None
                return row[0] if row and len(row) else None
        cur = c.connection.execute(sql, args)
        return cur.lastrowid


def hash_pw(pw: str) -> str:
    salt = secrets.token_hex(16)
    h = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 200_000).hex()
    return f"{salt}${h}"


def check_pw(pw: str, stored: str) -> bool:
    salt, h = stored.split("$")
    test = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 200_000).hex()
    return secrets.compare_digest(test, h)
