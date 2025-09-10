import sqlite3
import logging
from contextlib import contextmanager
from config import DB_PATH

logger = logging.getLogger(__name__)

SCHEMA = """
PRAGMA journal_mode = WAL;

CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY,
  tg_id INTEGER UNIQUE NOT NULL,
  name TEXT,
  username TEXT,
  level_pref INTEGER DEFAULT 1,
  streak INTEGER DEFAULT 0,
  locale TEXT DEFAULT 'zh-CN',
  language_code TEXT DEFAULT 'en',
  created_at TEXT DEFAULT CURRENT_TIMESTAMP,
  is_banned INTEGER DEFAULT 0,
  is_premium INTEGER DEFAULT 0,
  premium_expires_at TEXT DEFAULT NULL
);

CREATE TABLE IF NOT EXISTS vocab (
  id INTEGER PRIMARY KEY,
  level INTEGER NOT NULL,
  hanzi TEXT NOT NULL,
  pinyin_tone TEXT NOT NULL,
  pinyin_numeric TEXT,
  pinyin_toneless TEXT,
  english TEXT NOT NULL,
  burmese_meaning TEXT, -- NEW COLUMN FOR MEANINGS
  pos TEXT,
  tags TEXT,
  example_hanzi TEXT,
  example_pinyin TEXT,
  example_english TEXT,
  example_burmese TEXT,
  version INTEGER NOT NULL,
  is_active INTEGER DEFAULT 1,
  UNIQUE(level, hanzi, pinyin_tone)
);

DROP TABLE IF EXISTS vocab_fts;
CREATE VIRTUAL TABLE vocab_fts USING fts5(
  hanzi, pinyin_tone, pinyin_numeric, pinyin_toneless, english,
  content='vocab', content_rowid='id'
);

DROP TRIGGER IF EXISTS vocab_ai;
CREATE TRIGGER vocab_ai AFTER INSERT ON vocab BEGIN
  INSERT INTO vocab_fts(rowid, hanzi, pinyin_tone, pinyin_numeric, pinyin_toneless, english)
  VALUES (new.id, new.hanzi, new.pinyin_tone, new.pinyin_numeric, new.pinyin_toneless, new.english);
END;

DROP TRIGGER IF EXISTS vocab_ad;
CREATE TRIGGER vocab_ad AFTER DELETE ON vocab BEGIN
  INSERT INTO vocab_fts(vocab_fts, rowid, hanzi, pinyin_tone, pinyin_numeric, pinyin_toneless, english)
  VALUES ('delete', old.id, old.hanzi, old.pinyin_tone, old.pinyin_numeric, old.pinyin_toneless, old.english);
END;

DROP TRIGGER IF EXISTS vocab_au;
CREATE TRIGGER vocab_au AFTER UPDATE ON vocab BEGIN
  INSERT INTO vocab_fts(vocab_fts, rowid) VALUES('delete', old.id);
  INSERT INTO vocab_fts(rowid, hanzi, pinyin_tone, pinyin_numeric, pinyin_toneless, english)
  VALUES (new.id, new.hanzi, new.pinyin_tone, new.pinyin_numeric, new.pinyin_toneless, new.english);
END;

CREATE TABLE IF NOT EXISTS bookmarks (
  id INTEGER PRIMARY KEY,
  user_id INTEGER NOT NULL,
  vocab_id INTEGER NOT NULL,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY(user_id) REFERENCES users(id),
  FOREIGN KEY(vocab_id) REFERENCES vocab(id),
  UNIQUE(user_id, vocab_id)
);
CREATE TABLE IF NOT EXISTS srs_reviews (
  id INTEGER PRIMARY KEY,
  user_id INTEGER NOT NULL,
  vocab_id INTEGER NOT NULL,
  due_at TEXT NOT NULL,
  ease REAL DEFAULT 2.5,
  interval INTEGER DEFAULT 1,
  reps INTEGER DEFAULT 0,
  lapses INTEGER DEFAULT 0,
  last_result INTEGER DEFAULT NULL,
  FOREIGN KEY(user_id) REFERENCES users(id),
  FOREIGN KEY(vocab_id) REFERENCES vocab(id),
  UNIQUE(user_id, vocab_id)
);
CREATE TABLE IF NOT EXISTS uploads (
  id INTEGER PRIMARY KEY,
  admin_tg_id INTEGER NOT NULL,
  level INTEGER NOT NULL,
  filename TEXT NOT NULL,
  version INTEGER NOT NULL,
  imported_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS grammar_links (
    id INTEGER PRIMARY KEY,
    level INTEGER NOT NULL,
    button_text TEXT NOT NULL,
    url TEXT NOT NULL,
    is_active INTEGER DEFAULT 1,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS activation_keys (
    id INTEGER PRIMARY KEY,
    key_code TEXT UNIQUE NOT NULL,
    duration_type TEXT NOT NULL,
    used_by_user_id INTEGER,
    used_at TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(used_by_user_id) REFERENCES users(id)
);
"""

@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

def init_db():
    try:
        with get_db() as conn:
            conn.executescript(SCHEMA)
            logger.info("Database initialized successfully.")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise