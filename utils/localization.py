import json
import os
from functools import lru_cache

@lru_cache(maxsize=10)
def _load_language_file(lang_code: str):
    """Loads a language JSON file from the locales directory."""
    path = os.path.join("locales", f"{lang_code}.json")
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {} # Return empty dict if language file doesn't exist

def t(key: str, lang_code: str = 'en', **kwargs) -> str:
    """
    Translates a given key into the specified language.
    Falls back to English if the key is not found in the target language.
    """
    if not lang_code:
        lang_code = 'en'
        
    # Load the target language and the fallback English language
    lang_data = _load_language_file(lang_code)
    fallback_data = _load_language_file('en')

    # Get the translated string, using English as a fallback
    translated_string = lang_data.get(key, fallback_data.get(key, key))

    # Format the string with any provided keyword arguments
    if kwargs:
        try:
            return translated_string.format(**kwargs)
        except (KeyError, ValueError):
            # If formatting fails, return the raw string to avoid a crash
            return translated_string
    return translated_string