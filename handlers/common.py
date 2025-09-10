from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler
from keyboards import main_menu_reply_keyboard
from utils.localization import t
from utils.bot_utils import get_user_language

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Displays a help message with all available commands."""
    lang_code = await get_user_language(update, context)
    help_text = t('help_text_html', lang_code)
    await update.message.reply_text(help_text, parse_mode="HTML")

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Cancels any ongoing conversation and returns to the main menu."""
    lang_code = await get_user_language(update, context)
    await update.message.reply_text(
        t('cancel_operation', lang_code),
        reply_markup=main_menu_reply_keyboard(lang_code)
    )
    context.user_data.clear() # Clear any session data
    return ConversationHandler.END