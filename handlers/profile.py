from datetime import datetime
from telegram import Update
from telegram.ext import ContextTypes
from services import user_service
from utils.time_utils import convert_utc_to_mmt
from utils.localization import t
from utils.bot_utils import get_user_language

async def show_profile(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    lang_code = await get_user_language(update, context)
    user_id = update.effective_user.id
    profile = user_service.get_user_profile(user_id)
    
    if not profile:
        await update.message.reply_text(t('profile_not_found', lang_code))
        return

    user_is_premium = user_service.is_premium_active(profile)

    text = (
        f"👤 <b>{t('your_profile', lang_code)}</b>\n\n"
        f"<b>{t('profile_name', lang_code)}:</b> {profile['name']}\n"
        f"<b>{t('profile_hsk_level', lang_code)}:</b> {profile['level_pref']}\n"
    )

    if user_is_premium:
        expiry_utc = datetime.strptime(profile['premium_expires_at'], '%Y-%m-%d %H:%M:%S')
        expiry_mmt = convert_utc_to_mmt(expiry_utc)
        text += (
            f"\n👑 <b>{t('profile_premium_status', lang_code)}: {t('active', lang_code)}</b>\n"
            f"<b>{t('profile_expires_on', lang_code)}:</b> {expiry_mmt.strftime('%d %b, %Y at %I:%M %p')}\n"
        )
    
    text += (
        f"\n📊 <b>{t('profile_stats', lang_code)}</b>\n"
        f"<b>{t('profile_streak', lang_code)}:</b> {profile['streak']} {t('days', lang_code)} 🔥\n"
        f"<b>{t('profile_bookmarks', lang_code)}:</b> {profile['bookmarks_count']} {t('words_saved', lang_code)}\n"
        f"<b>{t('profile_reviews_due', lang_code)}:</b> {profile['reviews_due_count']} {t('words_to_review', lang_code)}\n"
    )
    
    await update.message.reply_text(text, parse_mode="HTML")