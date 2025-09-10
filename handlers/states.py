# handlers/states.py

# Define all conversation states in one place for the master handler.

# Search states
SEARCH_CHOOSE_TYPE, SEARCH_GET_QUERY, SEARCH_VIEW_RESULTS = range(3)

# Premium activation states
PREMIUM_SHOW_PROMPT, PREMIUM_GET_KEY = range(3, 5)

# Admin states can remain in their own handlers as they are more complex,
# but we could merge them here too if needed. For now, we focus on the user-facing ones.