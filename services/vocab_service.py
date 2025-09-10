import logging
import pandas as pd
from pypinyin import pinyin, Style
from data_access.db import get_db

logger = logging.getLogger(__name__)

def get_pinyin_from_hanzi(hanzi_str: str) -> dict:
    if not hanzi_str or not isinstance(hanzi_str, str):
        return {"tone": "", "numeric": "", "toneless": ""}
    tone_list = [item[0] for item in pinyin(hanzi_str, style=Style.TONE)]
    numeric_list = [item[0] for item in pinyin(hanzi_str, style=Style.TONE3)]
    toneless_list = [item[0] for item in pinyin(hanzi_str, style=Style.NORMAL)]
    return {
        "tone": " ".join(tone_list),
        "numeric": " ".join(numeric_list),
        "toneless": "".join(toneless_list)
    }

def process_vocab_file(file_path: str, level: int, admin_tg_id: int):
    try:
        df = pd.read_excel(file_path, engine='openpyxl') if file_path.endswith('.xlsx') else pd.read_csv(file_path)
    except Exception as e:
        logger.error(f"Failed to read file {file_path}: {e}")
        return {"error": f"Could not read the file. Error: {e}"}

    df.columns = [str(c).lower().strip() for c in df.columns]
    required_columns = {'hanzi', 'english'}
    if not required_columns.issubset(df.columns):
        return {"error": f"Missing required columns: hanzi, english"}

    df = df.dropna(subset=['hanzi', 'english'])
    df = df.astype(str).replace('nan', '')

    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT MAX(version) FROM vocab WHERE level = ?", (level,))
        new_version = (cursor.fetchone()[0] or 0) + 1
        cursor.execute("UPDATE vocab SET is_active = 0 WHERE level = ?", (level,))
        
        inserted_count = 0
        skipped_count = 0

        for _, row in df.iterrows():
            try:
                hanzi_clean = row.get('hanzi', '').strip()
                if not hanzi_clean:
                    skipped_count += 1
                    continue

                pinyin_data = get_pinyin_from_hanzi(hanzi_clean)
                example_hanzi = row.get('example_hanzi', '').strip()
                example_pinyin_data = get_pinyin_from_hanzi(example_hanzi)

                cursor.execute(
                    """
                    INSERT INTO vocab (level, hanzi, pinyin_tone, pinyin_numeric, pinyin_toneless, english, burmese_meaning, pos, tags, 
                                     example_hanzi, example_pinyin, example_english, example_burmese, version, is_active)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
                    ON CONFLICT(level, hanzi, pinyin_tone) DO UPDATE SET
                        pinyin_numeric = excluded.pinyin_numeric,
                        pinyin_toneless = excluded.pinyin_toneless,
                        english = excluded.english,
                        burmese_meaning = excluded.burmese_meaning,
                        pos = excluded.pos,
                        tags = excluded.tags,
                        example_hanzi = excluded.example_hanzi,
                        example_pinyin = excluded.example_pinyin,
                        example_english = excluded.example_english,
                        example_burmese = excluded.example_burmese,
                        version = excluded.version,
                        is_active = 1;
                    """,
                    (
                        level, hanzi_clean, pinyin_data["tone"], pinyin_data["numeric"], pinyin_data["toneless"],
                        row.get('english', '').strip(), row.get('burmese_meaning', '').strip(),
                        row.get('pos', '').strip(), row.get('tags', '').strip(),
                        example_hanzi, example_pinyin_data["tone"], row.get('example_english', '').strip(),
                        row.get('example_burmese', '').strip(),
                        new_version
                    )
                )
                if cursor.rowcount > 0:
                    inserted_count += 1
                else:
                    skipped_count += 1
            except Exception as e:
                logger.warning(f"Skipping row for '{row.get('hanzi', 'N/A')}' due to error: {e}.")
                skipped_count += 1
        
        conn.commit()

    return {
        "inserted": inserted_count, "skipped": skipped_count,
        "total": len(df), "new_version": new_version
    }

def get_vocab_page(level: int, page: int = 1, page_size: int = 10):
    offset = (page - 1) * page_size
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM vocab WHERE level = ? AND is_active = 1", (level,))
        total_items = cursor.fetchone()[0]
        cursor.execute(
            "SELECT * FROM vocab WHERE level = ? AND is_active = 1 ORDER BY id LIMIT ? OFFSET ?",
            (level, page_size, offset)
        )
        items = [dict(row) for row in cursor.fetchall()]
        total_pages = (total_items + page_size - 1) // page_size
        return {
            "items": items, "current_page": page,
            "total_pages": total_pages, "total_items": total_items
        }

def get_vocab_by_id(vocab_id: int):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM vocab WHERE id = ?", (vocab_id,))
        row = cursor.fetchone()
        return dict(row) if row else None