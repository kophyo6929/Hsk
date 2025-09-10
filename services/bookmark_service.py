from data_access.db import get_db

def add_bookmark(user_id: int, vocab_id: int):
    """Adds a vocab item to a user's bookmarks."""
    with get_db() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO bookmarks (user_id, vocab_id) VALUES (?, ?)",
                (user_id, vocab_id)
            )
            conn.commit()
            return True
        except Exception: # Likely a UNIQUE constraint violation (already bookmarked)
            return False

def remove_bookmark(bookmark_id: int):
    """Removes a bookmark by its primary key."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM bookmarks WHERE id = ?", (bookmark_id,))
        conn.commit()

def get_bookmarks_page(user_id: int, page: int = 1, page_size: int = 10):
    """Fetches a paginated list of a user's bookmarked words."""
    offset = (page - 1) * page_size
    with get_db() as conn:
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM bookmarks WHERE user_id = ?", (user_id,))
        total_items = cursor.fetchone()[0]
        
        cursor.execute(
            """
            SELECT b.id as bookmark_id, v.* FROM bookmarks b
            JOIN vocab v ON b.vocab_id = v.id
            WHERE b.user_id = ? ORDER BY b.created_at DESC LIMIT ? OFFSET ?
            """,
            (user_id, page_size, offset)
        )
        items = [dict(row) for row in cursor.fetchall()]
        
        total_pages = (total_items + page_size - 1) // page_size
        return {
            "items": items,
            "current_page": page,
            "total_pages": total_pages
        }