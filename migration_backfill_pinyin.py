# migration_backfill_pinyin.py
import sqlite3
import re
import logging
from contextlib import contextmanager
from config import DB_PATH

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# This map is crucial for converting tone marks back to numbers
TONE_MAP = {
    'ā': 'a1', 'á': 'a2', 'ǎ': 'a3', 'à': 'a4', 'a': 'a5',
    'ō': 'o1', 'ó': 'o2', 'ǒ': 'o3', 'ò': 'o4', 'o': 'o5',
    'ē': 'e1', 'é': 'e2', 'ě': 'e3', 'è': 'e4', 'e': 'e5',
    'ī': 'i1', 'í': 'i2', 'ǐ': 'i3', 'ì': 'i4', 'i': 'i5',
    'ū': 'u1', 'ú': 'u2', 'ǔ': 'u3', 'ù': 'u4', 'u': 'u5',
    'ǖ': 'v1', 'ǘ': 'v2', 'ǚ': 'v3', 'ǜ': 'v4', 'ü': 'v5'
}

@contextmanager
def get_db_connection():
    conn = None
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        yield conn
    finally:
        if conn:
            conn.close()

def convert_toned_to_numeric(toned_str):
    """Converts pinyin with tone marks (nǐ hǎo) to numeric pinyin (ni3 hao3)."""
    syllables = toned_str.split()
    numeric_syllables = []
    for syl in syllables:
        tone_num = '5' # Default to neutral tone
        syl_no_tone = syl
        found_tone = False
        for char in syl:
            if char in TONE_MAP:
                replacement = TONE_MAP[char]
                syl_no_tone = syl.replace(char, replacement[0], 1)
                tone_num = replacement[1]
                found_tone = True
                break
        if not found_tone: # Handle cases like 'ma' for neutral tone
            if 'a' in TONE_MAP and 'a' in syl: tone_num = TONE_MAP['a'][1]
            elif 'o' in TONE_MAP and 'o' in syl: tone_num = TONE_MAP['o'][1]
            elif 'e' in TONE_MAP and 'e' in syl: tone_num = TONE_MAP['e'][1]
            # Handle i, u, ü without explicit tone mark but should be neutral
        
        numeric_syllables.append(f"{syl_no_tone}{tone_num}")
    return " ".join(numeric_syllables)

def remove_pinyin_tones(pinyin_numeric):
    """Removes tone numbers and spaces, e.g., 'ni3 hao3' -> 'nihao'"""
    if not pinyin_numeric:
        return ""
    return re.sub(r'[1-5\s]', '', pinyin_numeric)


def run_migration():
    logging.info("Starting database migration for pinyin search...")
    with get_db_connection() as conn:
        cursor = conn.cursor()

        # 1. Add new columns to vocab table if they don't exist
        try:
            cursor.execute("ALTER TABLE vocab ADD COLUMN pinyin_numeric TEXT;")
            logging.info("Added 'pinyin_numeric' column to 'vocab' table.")
        except sqlite3.OperationalError as e:
            if "duplicate column name" in str(e):
                logging.warning("'pinyin_numeric' column already exists. Skipping.")
            else:
                raise
        
        try:
            cursor.execute("ALTER TABLE vocab ADD COLUMN pinyin_toneless TEXT;")
            logging.info("Added 'pinyin_toneless' column to 'vocab' table.")
        except sqlite3.OperationalError as e:
            if "duplicate column name" in str(e):
                logging.warning("'pinyin_toneless' column already exists. Skipping.")
            else:
                raise

        conn.commit()

        # 2. Backfill the new columns
        logging.info("Fetching existing vocab to backfill new pinyin columns...")
        cursor.execute("SELECT id, pinyin_tone FROM vocab WHERE pinyin_numeric IS NULL OR pinyin_toneless IS NULL")
        rows_to_update = cursor.fetchall()

        if not rows_to_update:
            logging.info("No rows need updating. Data is already up-to-date.")
        else:
            logging.info(f"Found {len(rows_to_update)} rows to update.")
            for row in rows_to_update:
                pinyin_numeric = convert_toned_to_numeric(row['pinyin_tone'])
                pinyin_toneless = remove_pinyin_tones(pinyin_numeric)
                
                cursor.execute(
                    "UPDATE vocab SET pinyin_numeric = ?, pinyin_toneless = ? WHERE id = ?",
                    (pinyin_numeric, pinyin_toneless, row['id'])
                )
            conn.commit()
            logging.info("Successfully backfilled new pinyin columns.")

        # 3. Rebuild the FTS index
        logging.info("Rebuilding the vocab_fts index to include new columns...")
        try:
            cursor.execute("INSERT INTO vocab_fts(vocab_fts) VALUES('rebuild');")
            conn.commit()
            logging.info("FTS index rebuilt successfully.")
        except sqlite3.OperationalError as e:
            logging.error(f"Failed to rebuild FTS index: {e}")
            logging.error("You may need to manually update your FTS table schema in db.py and re-initialize.")

    logging.info("Migration complete!")

if __name__ == "__main__":
    run_migration()