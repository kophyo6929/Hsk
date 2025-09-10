# handlers/search.py

from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler
from services import search_service
from keyboards import search_type_keyboard, simple_search_results_keyboard
from .states import SEARCH_CHOOSE_TYPE, SEARCH_GET_QUERY, SEARCH_VIEW_RESULTS
from utils.localization import t
from utils.bot_utils import get_user_language

async def start_search(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Entry point for the search flow."""
    lang_code = await get_user_language(update, context)
    text = t("search_prompt_type", lang_code)
    
    # This function is now called from the main text router.
    # It sends the initial message and returns the next state for the master handler.
    await update.message.reply_text(text, reply_markup=search_type_keyboard(lang_code))
    return SEARCH_CHOOSE_TYPE

async def prompt_for_query(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handles the user choosing a search type (Hanzi, Pinyin, etc.)."""
    query = update.callback_query
    await query.answer()
    lang_code = await get_user_language(update, context)
    
    search_type = query.data.split(':')[-1]
    context.user_data['search_type'] = search_type
    
    search_type_display_key = f"search_by_{search_type}"
    search_type_display = ' '.join(t(search_type_display_key, lang_code).split(' ')[1:])
    prompt_text = t("search_prompt_query", lang_code, search_type=search_type_display)
    
    await query.edit_message_text(prompt_text)
    return SEARCH_GET_QUERY

async def perform_search(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Receives the user's text query and shows results."""
    lang_code = await get_user_language(update, context)
    search_type = context.user_data.get('search_type')
    query_text = update.message.text.strip()

    results = search_service.search_by_type(query_text, search_type, limit=3)
    
    if not results:
        message_text = t("search_no_results", lang_code, query=query_text, search_type=search_type)
    else:
        message_text = t("search_results_found", lang_code, count=len(results), query=query_text)

    reply_markup = simple_search_results_keyboard(results, search_type, lang_code)
    await update.message.reply_text(message_text, parse_mode="HTML", reply_markup=reply_markup)
    return SEARCH_VIEW_RESULTS

async def restart_search_flow(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handles 'New Search' button, restarting the flow cleanly."""
    lang_code = await get_user_language(update, context)
    text = t("search_prompt_type", lang_code)
    await update.callback_query.edit_message_text(text, reply_markup=search_type_keyboard(lang_code))
    return SEARCH_CHOOSE_TYPE

# We no longer define search_conv_handler here. It will be part of the master handler in bot.py.