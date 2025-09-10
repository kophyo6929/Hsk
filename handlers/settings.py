from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from services import user_service
from utils.localization import t
from utils.bot_utils import get_user_language
from keyboards import main_menu_reply_keyboard # NEW IMPORT

def settings_menu_keyboard(lang_code: str):
    keyboard = [
        [InlineKeyboardButton("🇬🇧 English", callback_data="settings:lang:en")],
        [InlineKeyboardButton("🇲🇲 မြန်မာဘာသာ", callback_data="settings:lang:my")],
        [InlineKeyboardButton(t("back_to_main_menu", lang_code), callback_data="main:menu")]
    ]
    return InlineKeyboardMarkup(keyboard)

async def start_settings(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Shows the settings menu, specifically for language selection."""
    lang_code = await get_user_language(update, context)
    text = t("settings_prompt", lang_code)
    
    if update.callback_query:
        await update.callback_query.edit_message_text(text, reply_markup=settings_menu_keyboard(lang_code))
    else:
        await update.message.reply_text(text, reply_markup=settings_menu_keyboard(lang_code))

async def set_language(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Updates the user's language preference and immediately updates the main menu."""
    query = update.callback_query
    await query.answer()
    
    new_lang_code = query.data.split(':')[-1]
    user_ef = update.effective_user
    
    user_service.update_user_language(user_ef.id, new_lang_code)
    context.user_data['lang_code'] = new_lang_code
    
    lang_name = "English" if new_lang_code == 'en' else "မြန်မာဘာသာ"
    text = t("settings_lang_set", new_lang_code, language_name=lang_name)
    
    # Edit the inline message to show confirmation
    await query.edit_message_text(text, reply_markup=settings_menu_keyboard(new_lang_code))
    
    # --- NEW: Send a new message with the updated reply keyboard ---
    await query.message.reply_text(
        text=t("main_menu_active", new_lang_code),
        reply_markup=main_menu_reply_keyboard(new_lang_code)
    )