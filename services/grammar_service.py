from data_access.db import get_db

def add_link(level: int, button_text: str, url: str):
    """Adds a new grammar link to the database."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO grammar_links (level, button_text, url) VALUES (?, ?, ?)",
            (level, button_text, url)
        )
        conn.commit()

def get_links_for_level(level: int):
    """Retrieves all active grammar links for a specific HSK level."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM grammar_links WHERE level = ? AND is_active = 1",
            (level,)
        )
        return [dict(row) for row in cursor.fetchall()]

def delete_link(link_id: int):
    """Deletes a grammar link by its ID."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM grammar_links WHERE id = ?", (link_id,))
        conn.commit()