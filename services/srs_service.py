import logging
from datetime import datetime, timedelta
from data_access.db import get_db

logger = logging.getLogger(__name__)

def _calculate_sm2(grade: int, ease: float, interval: int, reps: int, lapses: int):
    """Implementation of a modified SM-2 algorithm."""
    if grade < 2:
        reps = 0
        lapses += 1
        interval = 1
        ease = max(1.3, ease - 0.2)
    else:
        reps += 1
        if reps == 1: interval = 1
        elif reps == 2: interval = 6
        else: interval = round(interval * ease)
        ease += 0.1 - (3 - grade) * (0.08 + (3 - grade) * 0.02)
        ease = max(1.3, ease)
    due_date = datetime.utcnow() + timedelta(days=interval)
    return {
        "ease": ease, "interval": interval, "reps": reps, "lapses": lapses,
        "due_at": due_date.strftime("%Y-%m-%d %H:%M:%S")
    }

def add_word_to_srs(user_id: int, vocab_id: int):
    """Adds a word to a user's SRS queue or resets it if already there."""
    with get_db() as conn:
        cursor = conn.cursor()
        due_at = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute(
            """
            INSERT INTO srs_reviews (user_id, vocab_id, due_at) VALUES (?, ?, ?)
            ON CONFLICT(user_id, vocab_id) DO UPDATE SET
            due_at = ?, ease = 2.5, interval = 1, reps = 0, lapses = 0
            """, (user_id, vocab_id, due_at, due_at)
        )
        conn.commit()

def get_full_review_queue(user_id: int):
    """Gets all due cards for a user for a single session."""
    now_utc = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT srs.id as srs_id, v.hanzi, v.pinyin_tone, v.english
            FROM srs_reviews srs
            JOIN vocab v ON srs.vocab_id = v.id
            WHERE srs.user_id = ? AND srs.due_at <= ?
            ORDER BY srs.due_at
            """, (user_id, now_utc)
        )
        return [dict(row) for row in cursor.fetchall()]

def update_review_card(srs_id: int, grade: int):
    """Updates a card's SRS data after a user grades it."""
    with get_db() as conn:
        cursor = conn.cursor()
        current = cursor.execute("SELECT ease, interval, reps, lapses FROM srs_reviews WHERE id = ?", (srs_id,)).fetchone()
        if not current: return None
        new_data = _calculate_sm2(grade, current['ease'], current['interval'], current['reps'], current['lapses'])
        cursor.execute(
            """
            UPDATE srs_reviews SET due_at = ?, ease = ?, interval = ?, reps = ?, lapses = ?, last_result = ?
            WHERE id = ?
            """,
            (new_data['due_at'], new_data['ease'], new_data['interval'], new_data['reps'], new_data['lapses'], grade, srs_id)
        )
        conn.commit()

def delete_review_card(srs_id: int):
    """Permanently deletes a card from the user's review queue."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM srs_reviews WHERE id = ?", (srs_id,))
        conn.commit()

def get_due_card_count(user_id: int):
    """Counts how many cards are due for a user right now."""
    now_utc = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM srs_reviews WHERE user_id = ? AND due_at <= ?", (user_id, now_utc))
        return cursor.fetchone()[0]