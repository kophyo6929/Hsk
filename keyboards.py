# keyboards.py

from telegram import ReplyKeyboardMarkup, InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton
from utils.localization import t

# --- English constants for MessageHandler filters ---
LEARN_BUTTON = "📚 Learn"
REVIEW_BUTTON = "🔄 Review"
SEARCH_BUTTON = "🔍 Search"
BOOKMARKS_BUTTON = "🔖 Bookmarks"
PROFILE_BUTTON = "👤 Profile"
ACTIVATE_PREMIUM_BUTTON = "🔑 Activate Premium"
SETTINGS_BUTTON = "⚙️ Settings"

def main_menu_reply_keyboard(lang_code: str = 'en'):
    keyboard = [
        [KeyboardButton(t("learn_button", lang_code)), KeyboardButton(t("review_button", lang_code))],
        [KeyboardButton(t("search_button", lang_code)), KeyboardButton(t("bookmarks_button", lang_code))],
        [KeyboardButton(t("profile_button", lang_code)), KeyboardButton(t("premium_button", lang_code))],
        [KeyboardButton(t("settings_button", lang_code))]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

def search_type_keyboard(lang_code: str):
    keyboard = [
        [InlineKeyboardButton(t("search_by_hanzi", lang_code), callback_data="search:type:hanzi")],
        [InlineKeyboardButton(t("search_by_pinyin", lang_code), callback_data="search:type:pinyin")],
        [InlineKeyboardButton(t("search_by_english", lang_code), callback_data="search:type:english")],
        [InlineKeyboardButton(t("back_to_main_menu", lang_code), callback_data="main:menu")]
    ]
    return InlineKeyboardMarkup(keyboard)

def simple_search_results_keyboard(items, search_type: str, lang_code: str):
    buttons = []
    for item in items:
        buttons.append([InlineKeyboardButton(f"{item['hanzi']} ({item['pinyin_tone']})", callback_data=f"search:item:{item['id']}")])
    
    buttons.append(
        [InlineKeyboardButton(f"🔄 {t('search_again_button', lang_code, search_type=search_type.capitalize())}", callback_data=f"search:again:{search_type}")]
    )
    buttons.append([InlineKeyboardButton(f"« {t('new_search_button', lang_code)}", callback_data="search:start")])
    return InlineKeyboardMarkup(buttons)

def vocab_item_keyboard(vocab_id: int, is_bookmarked: bool, back_callback_data: str, lang_code: str):
    bookmark_text = t("detail_unbookmark", lang_code) if is_bookmarked else t("detail_bookmark", lang_code)
    bookmark_action = "remove" if is_bookmarked else "add"
    encoded_back_callback = back_callback_data.replace(':', '_')
    bookmark_callback = f"bookmark:{bookmark_action}:{vocab_id}:{encoded_back_callback}"
    buttons = [
        [InlineKeyboardButton(t("detail_add_srs", lang_code), callback_data=f"srs:add:{vocab_id}")],
        [InlineKeyboardButton(bookmark_text, callback_data=bookmark_callback)],
        [InlineKeyboardButton(t("back_button", lang_code), callback_data=back_callback_data)]
    ]
    return InlineKeyboardMarkup(buttons)

def learn_level_keyboard(lang_code: str):
    keyboard = [
        [InlineKeyboardButton(f"HSK {i}", callback_data=f"learn:level:{i}") for i in range(1, 4)],
        [InlineKeyboardButton(f"HSK {i}", callback_data=f"learn:level:{i}") for i in range(4, 7)],
        [InlineKeyboardButton(t("back_to_main_menu", lang_code), callback_data="main:menu")]
    ]
    return InlineKeyboardMarkup(keyboard)

def learn_content_type_keyboard(level: int, lang_code: str):
    keyboard = [
        [InlineKeyboardButton(f"📖 {t('vocabulary', lang_code)}", callback_data=f"learn:vocab:{level}:1"), 
         InlineKeyboardButton(f"✍️ {t('grammar', lang_code)}", callback_data=f"learn:grammar:{level}")],
        [InlineKeyboardButton(t("back_to_levels", lang_code), callback_data="learn:choose_level")]
    ]
    return InlineKeyboardMarkup(keyboard)

def grammar_links_keyboard(links, level: int, lang_code: str):
    buttons = [[InlineKeyboardButton(f"🔗 {link['button_text']}", url=link['url'])] for link in links]
    buttons.append([InlineKeyboardButton(t("back_button", lang_code), callback_data=f"learn:level:{level}")])
    return InlineKeyboardMarkup(buttons)

def vocab_pagination_keyboard_advanced(level: int, current_page: int, total_pages: int, lang_code: str):
    row = []
    if current_page > 10: row.append(InlineKeyboardButton("« 10", callback_data=f"learn:page:{level}:{current_page - 10}"))
    if current_page > 1: row.append(InlineKeyboardButton("<", callback_data=f"learn:page:{level}:{current_page - 1}"))
    row.append(InlineKeyboardButton(f"{current_page}/{total_pages}", callback_data="no_op"))
    if current_page < total_pages: row.append(InlineKeyboardButton(">", callback_data=f"learn:page:{level}:{current_page + 1}"))
    if current_page <= total_pages - 10: row.append(InlineKeyboardButton("10 »", callback_data=f"learn:page:{level}:{current_page + 10}"))
    back_button = [InlineKeyboardButton(t("back_to_content_choice", lang_code), callback_data=f"learn:level:{level}")]
    return InlineKeyboardMarkup([row, back_button])

def vocab_list_keyboard(items, level: int, current_page: int, total_pages: int, lang_code: str):
    buttons = [[InlineKeyboardButton(f"{item['hanzi']} ({item['pinyin_tone']})", callback_data=f"learn:item:{item['id']}")] for item in items]
    pagination_markup = vocab_pagination_keyboard_advanced(level, current_page, total_pages, lang_code)
    buttons.extend(pagination_markup.inline_keyboard)
    return InlineKeyboardMarkup(buttons)

def review_card_navigation_keyboard(srs_id: int, index: int, total: int, lang_code: str):
    row1 = [InlineKeyboardButton(t('review_show_answer', lang_code), callback_data=f"review:answer:{srs_id}:{index}")]
    row2 = []
    if index > 0: row2.append(InlineKeyboardButton("< Prev", callback_data=f"review:nav:{index - 1}"))
    row2.append(InlineKeyboardButton(f"🗑️ {t('review_delete', lang_code)}", callback_data=f"review:delete:{srs_id}:{index}"))
    if index < total - 1: row2.append(InlineKeyboardButton("Next >", callback_data=f"review:nav:{index + 1}"))
    row3 = [InlineKeyboardButton(t('review_end_session', lang_code), callback_data="review:stop")]
    return InlineKeyboardMarkup([row1, row2, row3])

def review_grading_keyboard(srs_id: int, index: int, lang_code: str):
    buttons = [
        [InlineKeyboardButton(t('review_again', lang_code), callback_data=f"review:grade:{srs_id}:{index}:0"), 
         InlineKeyboardButton(t('review_hard', lang_code), callback_data=f"review:grade:{srs_id}:{index}:1")],
        [InlineKeyboardButton(t('review_good', lang_code), callback_data=f"review:grade:{srs_id}:{index}:2"), 
         InlineKeyboardButton(t('review_easy', lang_code), callback_data=f"review:grade:{srs_id}:{index}:3")]
    ]
    return InlineKeyboardMarkup(buttons)

def bookmarks_list_keyboard(items, current_page: int, total_pages: int, has_items: bool, lang_code: str):
    buttons = []
    if has_items:
        buttons.append([InlineKeyboardButton(f"🎯 {t('practice_bookmarks', lang_code)}", callback_data="bookmark:practice")])
    for item in items:
        buttons.append([InlineKeyboardButton(f"{item['hanzi']} ({item['pinyin_tone']})", callback_data=f"bookmark:view:{item['id']}:{item['bookmark_id']}")])
    pagination_row = []
    if current_page > 1: pagination_row.append(InlineKeyboardButton("< Prev", callback_data=f"bookmark:page:{current_page - 1}"))
    if total_pages > 1: pagination_row.append(InlineKeyboardButton(f"{current_page}/{total_pages}", callback_data="no_op"))
    if current_page < total_pages: pagination_row.append(InlineKeyboardButton("Next >", callback_data=f"bookmark:page:{current_page + 1}"))
    if pagination_row: buttons.append(pagination_row)
    buttons.append([InlineKeyboardButton(t("back_to_main_menu", lang_code), callback_data="main:menu")])
    return InlineKeyboardMarkup(buttons)

def bookmark_item_keyboard(bookmark_id: int, page: int, lang_code: str):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(f"🗑️ {t('remove_bookmark', lang_code)}", callback_data=f"bookmark:removepage:{bookmark_id}:{page}")],
        [InlineKeyboardButton(t('back_to_bookmarks', lang_code), callback_data=f"bookmark:page:{page}")]
    ])

def premium_features_keyboard(lang_code: str):
    keyboard = [
        [InlineKeyboardButton(t("premium_enter_key_button", lang_code), callback_data="premium:prompt_for_key")],
        [InlineKeyboardButton(t("back_to_main_menu", lang_code), callback_data="main:menu")]
    ]
    return InlineKeyboardMarkup(keyboard)

def admin_broadcast_confirm_keyboard(lang_code: str):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Send Broadcast", callback_data="admin:broadcast:send")],
        [InlineKeyboardButton("❌ Cancel", callback_data="admin:broadcast:cancel")]
    ])

def force_join_keyboard(channel_username: str):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("➡️ Join Channel", url=f"https://t.me/{channel_username.lstrip('@')}")],
        [InlineKeyboardButton("✅ I have joined", callback_data="user:check_join")]
    ])

def premium_prompt_keyboard(level: int):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🔑 Activate Premium", callback_data="premium:activate_start")],
        [InlineKeyboardButton("« Not Interested", callback_data="learn:choose_level")]
    ])

def admin_menu_keyboard():
    keyboard = [
        [InlineKeyboardButton("📢 Broadcast", callback_data="admin:broadcast_start")],
        [InlineKeyboardButton("👥 User Management", callback_data="admin:users_menu:1")],
        [InlineKeyboardButton("🔑 Generate Keys", callback_data="admin:keys_menu")],
        [InlineKeyboardButton("📊 View Keys", callback_data="admin:keys_view:1")],
        [InlineKeyboardButton("📤 Upload Vocab", callback_data="admin:upload_vocab")],
        [InlineKeyboardButton("🔗 Manage Grammar Links", callback_data="admin:grammar_menu")],
        [InlineKeyboardButton("💾 Download Database", callback_data="admin:backup_db")],
        [InlineKeyboardButton("« Back to Main Menu", callback_data="main:menu")]
    ]
    return InlineKeyboardMarkup(keyboard)

def admin_user_list_keyboard(users, page, total_pages):
    buttons = []
    for user in users:
        status_icon = "👑" if user.get('is_premium_active') else ("⛔" if user['is_banned'] else "👤")
        buttons.append([InlineKeyboardButton(f"{status_icon} {user['name'] or user['tg_id']}", callback_data=f"admin:user_view:{user['tg_id']}")])
    pagination_row = []
    if page > 1: pagination_row.append(InlineKeyboardButton("« Prev", callback_data=f"admin:users_menu:{page-1}"))
    if total_pages > 1: pagination_row.append(InlineKeyboardButton(f"{page}/{total_pages}", callback_data="no_op"))
    if page < total_pages: pagination_row.append(InlineKeyboardButton("Next »", callback_data=f"admin:users_menu:{page+1}"))
    if pagination_row: buttons.append(pagination_row)
    buttons.append([InlineKeyboardButton("« Back to Admin Menu", callback_data="admin:menu")])
    return InlineKeyboardMarkup(buttons)

def admin_user_details_keyboard(tg_id, is_banned, current_page):
    ban_text = "✅ Unban User" if is_banned else "🚫 Ban User"
    ban_action = "unban" if is_banned else "ban"
    keyboard = [
        [InlineKeyboardButton(ban_text, callback_data=f"admin:user_{ban_action}:{tg_id}:{current_page}")],
        [InlineKeyboardButton("« Back to User List", callback_data=f"admin:users_menu:{current_page}")]
    ]
    return InlineKeyboardMarkup(keyboard)

def admin_keys_menu_keyboard():
    keyboard = [
        [InlineKeyboardButton("Generate Premium Keys", callback_data="admin:keys_generate_start")],
        [InlineKeyboardButton("« Back to Admin Menu", callback_data="admin:menu")]
    ]
    return InlineKeyboardMarkup(keyboard)

def admin_keys_list_keyboard(keys, page, total_pages):
    buttons = []
    for key in keys:
        if key['used_by_name']:
            user_info = f" (Used by: {key['used_by_name']})"
            icon = "✅"
            callback_data = f"admin:user_view:{key['used_by_tg_id']}"
        else:
            user_info = " (Unused)"
            icon = "🔑"
            callback_data = "no_op"
        button_text = f"{icon} {key['key_code']}{user_info}"
        buttons.append([InlineKeyboardButton(button_text, callback_data=callback_data)])
    pagination_row = []
    if page > 1: pagination_row.append(InlineKeyboardButton("« Prev", callback_data=f"admin:keys_view:{page-1}"))
    if total_pages > 1: pagination_row.append(InlineKeyboardButton(f"{page}/{total_pages}", callback_data="no_op"))
    if page < total_pages: pagination_row.append(InlineKeyboardButton("Next »", callback_data=f"admin:keys_view:{page+1}"))
    if pagination_row: buttons.append(pagination_row)
    buttons.append([InlineKeyboardButton("« Back to Admin Menu", callback_data="admin:menu")])
    return InlineKeyboardMarkup(buttons)

def admin_grammar_menu_keyboard():
    keyboard = [
        [InlineKeyboardButton("➕ Add New Link (via command)", callback_data="admin:grammar_add_info")],
        [InlineKeyboardButton("🗑️ Delete a Link", callback_data="admin:grammar_delete_level_select")],
        [InlineKeyboardButton("« Back to Admin Panel", callback_data="admin:menu")]
    ]
    return InlineKeyboardMarkup(keyboard)

def admin_grammar_level_select_keyboard():
    keyboard = [
        [InlineKeyboardButton(f"HSK {i}", callback_data=f"admin:grammar_list_delete:{i}") for i in range(1, 4)],
        [InlineKeyboardButton(f"HSK {i}", callback_data=f"admin:grammar_list_delete:{i}") for i in range(4, 7)],
        [InlineKeyboardButton("« Back to Grammar Menu", callback_data="admin:grammar_menu")]
    ]
    return InlineKeyboardMarkup(keyboard)

def admin_grammar_delete_list_keyboard(links, level):
    buttons = []
    for link in links:
        buttons.append([InlineKeyboardButton(f"🗑️ {link['button_text']}", callback_data=f"admin:grammar_delete_confirm:{link['id']}:{level}")])
    buttons.append([InlineKeyboardButton("« Back to Level Select", callback_data="admin:grammar_delete_level_select")])
    return InlineKeyboardMarkup(buttons)