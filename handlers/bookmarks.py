from telegram import Update
from telegram.ext import ContextTypes
from services import user_service, bookmark_service, srs_service
from keyboards import bookmarks_list_keyboard, bookmark_item_keyboard
from . import review 
from .learn import show_item_details
from utils.localization import t
from utils.bot_utils import get_user_language

async def show_bookmarks_page(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    lang_code = await get_user_language(update, context)
    user_db_id = user_service.get_or_create_user(update.effective_user.id, update.effective_user.full_name)['id']
    
    page = 1
    if update.callback_query:
        await update.callback_query.answer()
        parts = update.callback_query.data.split(':')
        if len(parts) > 2 and parts[2].isdigit():
            page = int(parts[2])
    
    context.user_data['current_bookmark_page'] = page
    data = bookmark_service.get_bookmarks_page(user_db_id, page)

    message_text = f"🔖 <b>{t('your_bookmarks', lang_code)}</b>\n\n"
    has_items = bool(data['items'])
    if not has_items:
        message_text += t('no_bookmarks_yet', lang_code)
    else:
        message_text += t('here_are_your_saved_words', lang_code)
    
    reply_markup = bookmarks_list_keyboard(data['items'], data['current_page'], data['total_pages'], has_items, lang_code)
    
    if update.callback_query:
        await update.callback_query.edit_message_text(message_text, parse_mode="HTML", reply_markup=reply_markup)
    else:
        await update.message.reply_text(message_text, parse_mode="HTML", reply_markup=reply_markup)

async def practice_bookmarks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    lang_code = await get_user_language(update, context)
    user_db_id = user_service.get_or_create_user(update.effective_user.id, "")['id']
    
    bookmarks_data = bookmark_service.get_bookmarks_page(user_db_id, 1, 9999)
    bookmarked_items = bookmarks_data['items']

    if not bookmarked_items:
        await query.edit_message_text(t('no_bookmarks_to_practice', lang_code))
        return
        
    for item in bookmarked_items:
        srs_service.add_word_to_srs(user_db_id, item['id'])

    await query.edit_message_text(t('bookmarks_ready_for_review', lang_code))
    await review.start_review(update, context)

async def add_or_remove_bookmark_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    parts = query.data.split(':')
    action, vocab_id = parts[1], int(parts[2])
    lang_code = await get_user_language(update, context)
    user_db_id = user_service.get_or_create_user(update.effective_user.id, "")['id']

    if action == "add":
        if bookmark_service.add_bookmark(user_db_id, vocab_id):
            await query.answer(t('bookmark_added_alert', lang_code), show_alert=True)
        else:
            await query.answer(t('already_bookmarked_alert', lang_code), show_alert=True)
    elif action == "remove":
        all_bookmarks = bookmark_service.get_bookmarks_page(user_db_id, 1, 9999)['items']
        bookmark_to_remove = next((b for b in all_bookmarks if b['id'] == vocab_id), None)
        if bookmark_to_remove:
            bookmark_service.remove_bookmark(bookmark_to_remove['bookmark_id'])
            await query.answer(t('bookmark_removed_alert', lang_code), show_alert=True)

    await show_item_details(update, context, vocab_id)

async def remove_bookmark_from_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    _, _, bookmark_id_str, page_str = query.data.split(':')
    bookmark_id, page = int(bookmark_id_str), int(page_str)
    lang_code = await get_user_language(update, context)
    
    bookmark_service.remove_bookmark(bookmark_id)
    await query.answer(t('bookmark_removed_alert_short', lang_code), show_alert=True)
    
    query.data = f"bookmark:page:{page}"
    await show_bookmarks_page(update, context)

async def view_bookmark_item(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    _, _, vocab_id_str, bookmark_id_str = query.data.split(':')
    vocab_id = int(vocab_id_str)

    page = context.user_data.get('current_bookmark_page', 1)
    back_callback = f"bookmark:page:{page}"
    context.user_data['item_view_back_callback'] = back_callback

    await show_item_details(update, context, vocab_id)