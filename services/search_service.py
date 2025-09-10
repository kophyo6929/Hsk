# services/search_service.py

from data_access.db import get_db
import re

def _execute_search(sql: str, params: tuple):
    """Helper function to execute a search query and return results."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(sql, params)
        return [dict(row) for row in cursor.fetchall()]

def _search_pinyin_prioritized(query: str, limit: int = 3) -> list:
    """
    Performs a tiered, CASE-INSENSITIVE search for pinyin.
    """
    # --- THIS IS THE FIX ---
    # Convert all user input to lowercase immediately.
    query = query.lower()
    # --- END OF FIX ---

    results = []
    seen_ids = set()
    
    query_toneless = re.sub(r'[1-5\s]', '', query)

    # --- Tier 1: Exact Matches ---
    exact_sql = """
        SELECT * FROM vocab
        WHERE pinyin_toneless = ? OR pinyin_numeric = ?
        LIMIT ?
    """
    tier1_results = _execute_search(exact_sql, (query_toneless, query, limit))
    for item in tier1_results:
        if item['id'] not in seen_ids:
            results.append(item)
            seen_ids.add(item['id'])

    if len(results) >= limit:
        return results[:limit]

    # --- Tier 2: FTS Prefix Match ---
    remaining_limit = limit - len(results)
    
    sanitized_for_sql = query.replace("'", "''")
    
    fts_query_parts = [f'{part}*' for part in sanitized_for_sql.split()]
    fts_query_fragment = ' '.join(fts_query_parts)

    match_expression = (
        f'pinyin_toneless : "{fts_query_fragment}" OR '
        f'pinyin_numeric : "{fts_query_fragment}" OR '
        f'pinyin_tone : "{fts_query_fragment}"'
    )

    not_in_clause = ','.join('?' for _ in seen_ids) or '0'
    
    fts_sql = f"""
        SELECT v.* FROM vocab v
        JOIN vocab_fts ON v.id = vocab_fts.rowid
        WHERE vocab_fts.rowid NOT IN ({not_in_clause})
        AND vocab_fts MATCH '{match_expression}'
        ORDER BY length(v.pinyin_tone)
        LIMIT ?
    """
    
    params = list(seen_ids) + [remaining_limit]
    tier2_results = _execute_search(fts_sql, tuple(params))
    
    for item in tier2_results:
        if item['id'] not in seen_ids:
            results.append(item)
            seen_ids.add(item['id'])

    return results[:limit]

def _search_english_prioritized(query: str, limit: int = 3) -> list:
    """
    Performs a reliable, tiered search for English using standard LIKE.
    """
    results = []
    seen_ids = set()

    # This search is already case-insensitive due to lower()
    exact_word_param = f'% {query} %'
    start_word_param = f'{query} %'
    end_word_param = f'% {query}'
    
    sql = """
        SELECT * FROM vocab 
        WHERE lower(english) = lower(?) 
           OR lower(english) LIKE lower(?) 
           OR lower(english) LIKE lower(?) 
           OR lower(english) LIKE lower(?)
        LIMIT ?
    """
    tier1_results = _execute_search(sql, (query, start_word_param, end_word_param, exact_word_param, limit))
    for item in tier1_results:
        if item['id'] not in seen_ids:
            results.append(item)
            seen_ids.add(item['id'])

    if len(results) >= limit:
        return results[:limit]

    remaining_limit = limit - len(results)
    substring_param = f'%{query}%'
    not_in_clause = ','.join('?' for _ in seen_ids) or '0'
    sql = f"""
        SELECT * FROM vocab
        WHERE id NOT IN ({not_in_clause})
        AND lower(english) LIKE lower(?)
        LIMIT ?
    """
    params = list(seen_ids) + [substring_param, remaining_limit]
    tier2_results = _execute_search(sql, tuple(params))
    for item in tier2_results:
        if item['id'] not in seen_ids:
            results.append(item)
            seen_ids.add(item['id'])
            
    return results[:limit]


def search_by_type(query: str, search_type: str, limit: int = 3):
    """
    Performs a targeted search based on the selected type.
    """
    if search_type == 'pinyin':
        return _search_pinyin_prioritized(query, limit)
    
    if search_type == 'hanzi':
        # Hanzi search is naturally case-insensitive
        sql = "SELECT * FROM vocab WHERE hanzi LIKE ? LIMIT ?"
        return _execute_search(sql, (f'{query}%', limit))
        
    if search_type == 'english':
        return _search_english_prioritized(query, limit)
            
    return []