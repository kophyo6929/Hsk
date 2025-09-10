from telegram import Update
from telegram.ext import ContextTypes
from services import srs_service, user_service
from keyboards import review_card_navigation_keyboard, review_grading_keyboard
from utils.localization import t
from utils.bot_utils import get_user_language

async def start_review(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    lang_code = await get_user_language(update, context)
    user_db_id = user_service.get_or_create_user(update.effective_user.id, "")['id']
    queue = srs_service.get_full_review_queue(user_db_id)
    
    if not queue:
        await update.message.reply_text(t('no_reviews_due', lang_code))
        return

    context.user_data['review_queue'] = queue
    context.user_data['review_index'] = 0
    await update.message.reply_text(t('starting_review_session', lang_code, count=len(queue)))
    await show_card_at_index(update, context, 0, new_message=True)

async def show_card_at_index(update: Update, context: ContextTypes.DEFAULT_TYPE, index: int, new_message: bool = False) -> None:
    lang_code = await get_user_language(update, context)
    queue = context.user_data.get('review_queue', [])
    if not queue or index >= len(queue):
        message = t('review_complete', lang_code)
        if update.callback_query:
            await update.callback_query.edit_message_text(message)
        else:
            await context.bot.send_message(chat_id=update.effective_chat.id, text=message)
        context.user_data.pop('review_queue', None)
        context.user_data.pop('review_index', None)
        return

    context.user_data['review_index'] = index
    card = queue[index]
    text = f"<b>{t('reviewing_card', lang_code, index=index + 1, total=len(queue))}</b>\n\n<tg-spoiler>{card['hanzi']}</tg-spoiler>"
    reply_markup = review_card_navigation_keyboard(card['srs_id'], index, len(queue), lang_code)
    
    if new_message:
        await context.bot.send_message(chat_id=update.effective_chat.id, text=text, parse_mode="HTML", reply_markup=reply_markup)
    else:
        if update.callback_query:
            await update.callback_query.edit_message_text(text, parse_mode="HTML", reply_markup=reply_markup)

async def navigate_review(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    new_index = int(query.data.split(':')[2])
    await show_card_at_index(update, context, new_index)

async def show_answer(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    lang_code = await get_user_language(update, context)
    _, _, srs_id_str, index_str = query.data.split(':')
    srs_id, index = int(srs_id_str), int(index_str)
    
    card = context.user_data['review_queue'][index]
    text = (f"<b>{card['hanzi']}</b>\n\n"
            f"<b>{t('detail_pinyin', lang_code)}:</b> {card['pinyin_tone']}\n"
            f"<i>{t('detail_meaning', lang_code)}:</i> {card['english']}\n\n"
            f"{t('how_well_remembered', lang_code)}")
    await query.edit_message_text(text, parse_mode="HTML", reply_markup=review_grading_keyboard(srs_id, index, lang_code))

async def grade_card(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    _, _, srs_id_str, index_str, grade_str = query.data.split(':')
    srs_id, index, grade = int(srs_id_str), int(index_str), int(grade_str)
    
    srs_service.update_review_card(srs_id, grade)
    context.user_data['review_queue'].pop(index)
    
    await show_card_at_index(update, context, index)

async def delete_card(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    lang_code = await get_user_language(update, context)
    await query.answer(t('review_deleted_alert', lang_code), show_alert=True)
    _, _, srs_id_str, index_str = query.data.split(':')
    srs_id, index = int(srs_id_str), int(index_str)

    srs_service.delete_review_card(srs_id)
    context.user_data['review_queue'].pop(index)
    await show_card_at_index(update, context, index)

async def stop_review(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    lang_code = await get_user_language(update, context)
    await query.edit_message_text(t('review_session_ended', lang_code))
    context.user_data.pop('review_queue', None)
    context.user_data.pop('review_index', None)