from telegram import Update
from telegram.ext import ContextTypes
from services import user_service

async def get_user_language(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    """
    Gets the user's language code from context cache or database.
    Defaults to 'en'.
    """
    if 'lang_code' in context.user_data:
        return context.user_data['lang_code']
    
    user_db = user_service.get_user_by_tg_id(update.effective_user.id)
    lang_code = user_db.get('language_code', 'en') if user_db else 'en'
    
    context.user_data['lang_code'] = lang_code
    return lang_code