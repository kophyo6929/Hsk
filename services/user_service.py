import logging
from datetime import datetime
from data_access.db import get_db

logger = logging.getLogger(__name__)

def is_premium_active(user: dict) -> bool:
    if not user or not user.get('is_premium'):
        return False
    if not user.get('premium_expires_at'):
        return False
    
    try:
        expiry_date = datetime.strptime(user['premium_expires_at'], '%Y-%m-%d %H:%M:%S')
        return datetime.utcnow() < expiry_date
    except (ValueError, TypeError):
        return False

def get_or_create_user(tg_id: int, name: str, username: str = None):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE tg_id = ?", (tg_id,))
        user_row = cursor.fetchone()
        if user_row:
            user = dict(user_row)
            if user.get('name') != name or user.get('username') != username:
                cursor.execute(
                    "UPDATE users SET name = ?, username = ? WHERE tg_id = ?",
                    (name, username, tg_id)
                )
                conn.commit()
                cursor.execute("SELECT * FROM users WHERE tg_id = ?", (tg_id,))
                user = dict(cursor.fetchone())
            return user
        else:
            logger.info(f"Creating new user: {tg_id}")
            cursor.execute("INSERT INTO users (tg_id, name, username) VALUES (?, ?, ?)", (tg_id, name, username))
            conn.commit()
            cursor.execute("SELECT * FROM users WHERE tg_id = ?", (tg_id,))
            new_user = cursor.fetchone()
            return dict(new_user)

def update_user_language(tg_id: int, lang_code: str):
    """Updates the language preference for a given user."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE users SET language_code = ? WHERE tg_id = ?", (lang_code, tg_id))
        conn.commit()
        logger.info(f"Set language to '{lang_code}' for user {tg_id}")

def get_user_by_tg_id(tg_id: int):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE tg_id = ?", (tg_id,))
        user = cursor.fetchone()
        return dict(user) if user else None

def get_user_profile(tg_id: int):
    user = get_user_by_tg_id(tg_id)
    if not user:
        return None
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM bookmarks WHERE user_id = ?", (user['id'],))
        bookmarks_count = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM srs_reviews WHERE user_id = ? AND due_at <= date('now')", (user['id'],))
        reviews_due_count = cursor.fetchone()[0]
        profile_data = dict(user)
        profile_data['bookmarks_count'] = bookmarks_count
        profile_data['reviews_due_count'] = reviews_due_count
        return profile_data

def get_all_user_ids():
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT tg_id FROM users WHERE is_banned = 0")
        return [row['tg_id'] for row in cursor.fetchall()]

def get_all_users_paginated(page: int = 1, page_size: int = 10):
    offset = (page - 1) * page_size
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM users")
        total_items = cursor.fetchone()[0]
        cursor.execute("SELECT * FROM users ORDER BY id DESC LIMIT ? OFFSET ?", (page_size, offset))
        items = [dict(row) for row in cursor.fetchall()]
        total_pages = (total_items + page_size - 1) // page_size or 1
        return {"items": items, "current_page": page, "total_pages": total_pages}

def ban_unban_user(tg_id: int, is_banned: bool):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE users SET is_banned = ? WHERE tg_id = ?", (1 if is_banned else 0, tg_id))
        conn.commit()
        return cursor.rowcount > 0

def deactivate_premium(user_db_id: int):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE users SET is_premium = 0 WHERE id = ?", (user_db_id,))
        conn.commit()
        logger.info(f"Deactivated premium for user ID {user_db_id}")