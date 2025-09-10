# handlers/premium.py

from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler
from keyboards import main_menu_reply_keyboard, premium_features_keyboard
from services import user_service, premium_service
from .states import PREMIUM_SHOW_PROMPT, PREMIUM_GET_KEY
from utils.localization import t
from utils.bot_utils import get_user_language

async def start_activation(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Starts the premium activation flow by showing the feature list."""
    lang_code = await get_user_language(update, context)
    text = t("premium_features_text", lang_code)
    reply_markup = premium_features_keyboard(lang_code)
    
    if update.callback_query:
        # This can be triggered from the premium-locked content prompt
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(text, parse_mode="HTML", reply_markup=reply_markup)
    elif update.message:
        # This is triggered by the main menu button
        await update.message.reply_text(text, parse_mode="HTML", reply_markup=reply_markup)
        
    return PREMIUM_SHOW_PROMPT

async def prompt_for_key(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handles the 'Enter Key' button press and asks the user for their key."""
    query = update.callback_query
    await query.answer()
    lang_code = await get_user_language(update, context)
    text = t("premium_enter_key", lang_code)
    await query.edit_message_text(text)
    return PREMIUM_GET_KEY

async def process_key(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Processes the activation key provided by the user."""
    lang_code = await get_user_language(update, context)
    key_code = update.message.text.strip()
    user_ef = update.effective_user
    user = user_service.get_or_create_user(user_ef.id, user_ef.full_name, user_ef.username)
    
    result = premium_service.activate_key(user['id'], key_code, lang_code)

    if result['success']:
        success_text = f"🎉 <b>{t('premium_success_title', lang_code)}</b> 🎉\n\n{result['message']}"
        await update.message.reply_text(
            success_text, parse_mode="HTML",
            reply_markup=main_menu_reply_keyboard(lang_code)
        )
        return ConversationHandler.END
    else:
        await update.message.reply_text(
            f"{result['message']}\n\n{t('try_again_or_cancel', lang_code)}"
        )
        return PREMIUM_GET_KEY

# We no longer define activate_premium_conv_handler here.