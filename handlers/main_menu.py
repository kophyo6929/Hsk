# handlers/main_menu.py

from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler
from services import user_service
from keyboards import main_menu_reply_keyboard
from . import learn, profile, review, bookmarks, settings, search, premium, common
from .decorators import check_channel_membership
from utils.localization import t
from utils.bot_utils import get_user_language

@check_channel_membership
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handles the /start command and the post-join check.
    This version is robust and works correctly from both a command and a callback query.
    """
    user = update.effective_user
    user_db = user_service.get_or_create_user(user.id, user.full_name, user.username)
    lang_code = user_db.get('language_code', 'en')
    context.user_data['lang_code'] = lang_code

    welcome_text = t("welcome_message", lang_code, user_name=user.first_name)

    if update.callback_query:
        # If triggered by a button, edit the button's message first
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(welcome_text)
        # Then, send a new message with the reply keyboard
        await update.callback_query.message.reply_text(
            text=t("main_menu_active", lang_code),
            reply_markup=main_menu_reply_keyboard(lang_code)
        )
    else: # If triggered by /start command
        await update.message.reply_text(welcome_text, reply_markup=main_menu_reply_keyboard(lang_code))

async def handle_join_check(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Handles the 'I have joined' button press by re-triggering the start logic.
    """
    await start(update, context)

async def show_main_menu_from_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Callback function to show the main menu, dismissing an inline keyboard."""
    query = update.callback_query
    await query.answer()
    lang_code = await get_user_language(update, context)
    await query.edit_message_text(t("main_menu_active", lang_code))

async def text_router(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """
    This is the master router and the main entry point for our new ConversationHandler.
    It checks the user's message and directs them to the correct starting state.
    If a conversation is already active, this will seamlessly start the new one.
    """
    lang_code = await get_user_language(update, context)
    text = update.message.text
    
    # --- Conversation Starters ---
    if text == t("search_button", lang_code):
        return await search.start_search(update, context)
    elif text == t("premium_button", lang_code):
        return await premium.start_activation(update, context)
    
    # --- Non-Conversation Actions ---
    if text == t("learn_button", lang_code):
        await learn.choose_level(update, context)
    elif text == t("review_button", lang_code):
        await review.start_review(update, context)
    elif text == t("bookmarks_button", lang_code):
        await bookmarks.show_bookmarks_page(update, context)
    elif text == t("profile_button", lang_code):
        await profile.show_profile(update, context)
    elif text == t("settings_button", lang_code):
        await settings.start_settings(update, context)
    
    # If it's a non-conversation action, we end any potential previous conversation state.
    return ConversationHandler.END