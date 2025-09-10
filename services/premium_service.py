import uuid
from datetime import datetime, timedelta
from data_access.db import get_db
from utils.time_utils import convert_utc_to_mmt
from utils.localization import t

DURATIONS = {
    '7DAY': 7,          # NEW DURATION ADDED
    '1MINUTE': 1 / 1440,
    '1MONTH': 30,
    '3MONTH': 90,
    '6MONTH': 180,
    '12MONTH': 365
}

def generate_keys(duration_type: str, count: int) -> list[str]:
    if duration_type not in DURATIONS and duration_type != 'LIFETIME':
        return []
    generated_keys = []
    with get_db() as conn:
        cursor = conn.cursor()
        for _ in range(count):
            unique_part = uuid.uuid4().hex.upper()[:12]
            key_code = f"{duration_type}-{unique_part}"
            cursor.execute("INSERT INTO activation_keys (key_code, duration_type) VALUES (?, ?)", (key_code, duration_type))
            generated_keys.append(key_code)
        conn.commit()
    return generated_keys

def activate_key(user_db_id: int, key_code: str, lang_code: str = 'en') -> dict:
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM activation_keys WHERE key_code = ?", (key_code,))
        key_data = cursor.fetchone()
        if not key_data:
            return {"success": False, "message": t('premium_invalid_key', lang_code)}
        if key_data['used_by_user_id'] is not None:
            return {"success": False, "message": t('premium_key_used', lang_code)}
        
        duration_type = key_data['duration_type']
        now = datetime.utcnow()
        expires_at_dt = None
        if duration_type == 'LIFETIME':
            expires_at_dt = datetime(2099, 12, 31, 23, 59, 59)
        elif duration_type in DURATIONS:
            expires_at_dt = now + timedelta(days=DURATIONS[duration_type])
        
        if not expires_at_dt:
             return {"success": False, "message": "Internal error: Invalid key duration type."}

        expires_at_str = expires_at_dt.strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("UPDATE users SET is_premium = 1, premium_expires_at = ? WHERE id = ?", (expires_at_str, user_db_id))
        cursor.execute("UPDATE activation_keys SET used_by_user_id = ?, used_at = ? WHERE id = ?", (user_db_id, now.strftime("%Y-%m-%d %H:%M:%S"), key_data['id']))
        conn.commit()
        
        mmt_expiry_dt = convert_utc_to_mmt(expires_at_dt)
        return {"success": True, "message": f"Premium Activated! Your access is valid until {mmt_expiry_dt.strftime('%B %d, %Y %H:%M:%S')} (Myanmar Time)."}

def get_all_keys_paginated(page: int = 1, page_size: int = 10):
    offset = (page - 1) * page_size
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM activation_keys")
        total_items = cursor.fetchone()[0]
        cursor.execute(
            """
            SELECT k.key_code, k.duration_type, k.used_at, u.name AS used_by_name, u.tg_id AS used_by_tg_id
            FROM activation_keys k
            LEFT JOIN users u ON k.used_by_user_id = u.id
            ORDER BY k.id DESC
            LIMIT ? OFFSET ?
            """,
            (page_size, offset)
        )
        items = [dict(row) for row in cursor.fetchall()]
        total_pages = (total_items + page_size - 1) // page_size or 1
        return {"items": items, "current_page": page, "total_pages": total_pages}

def get_users_with_expiring_premium(minutes_left: int):
    now_utc = datetime.utcnow()
    target_time = now_utc + timedelta(minutes=minutes_left)
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT tg_id FROM users
            WHERE is_premium = 1 AND premium_expires_at IS NOT NULL
            AND premium_expires_at > ? AND premium_expires_at <= ?
            """,
            (now_utc.strftime("%Y-%m-%d %H:%M:%S"), target_time.strftime("%Y-%m-%d %H:%M:%S"))
        )
        return [dict(row) for row in cursor.fetchall()]

def get_just_expired_users():
    """Finds users whose premium expired in the last minute."""
    now_utc = datetime.utcnow()
    one_minute_ago = now_utc - timedelta(minutes=1)
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT tg_id FROM users
            WHERE is_premium = 1 AND premium_expires_at IS NOT NULL
            AND premium_expires_at > ? AND premium_expires_at <= ?
            """,
            (one_minute_ago.strftime("%Y-%m-%d %H:%M:%S"), now_utc.strftime("%Y-%m-%d %H:%M:%S"))
        )
        return [dict(row) for row in cursor.fetchall()]