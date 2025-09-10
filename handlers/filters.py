# handlers/filters.py

import re
from telegram.ext import filters
from utils.localization import t

# --- Filter for all main menu buttons ---
# Used in ConversationHandler fallbacks to allow users to exit a conversation
# by clicking any main menu button.
button_keys = [
    "learn_button", "review_button", "search_button", "bookmarks_button",
    "profile_button", "premium_button", "settings_button"
]

all_button_texts = list(set(
    [t(key, "en") for key in button_keys] + 
    [t(key, "my") for key in button_keys]
))

main_menu_universal_filter = filters.Regex(f"^({'|'.join(re.escape(text) for text in all_button_texts)})$")

# --- Filters for specific ConversationHandler entry points ---
search_texts = [t("search_button", "en"), t("search_button", "my")]
search_entry_filter = filters.Regex(f"^({'|'.join(re.escape(text) for text in search_texts)})$")

premium_texts = [t("premium_button", "en"), t("premium_button", "my")]
premium_entry_filter = filters.Regex(f"^({'|'.join(re.escape(text) for text in premium_texts)})$")