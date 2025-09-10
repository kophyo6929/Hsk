from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ContextTypes
from telegram.error import BadRequest
from services import vocab_service, user_service, srs_service, grammar_service, bookmark_service
from keyboards import (
    learn_level_keyboard, vocab_list_keyboard, vocab_item_keyboard,
    learn_content_type_keyboard, grammar_links_keyboard
)
from .decorators import check_premium_access
from utils.localization import t
from utils.bot_utils import get_user_language

async def show_item_details(update: Update, context: ContextTypes.DEFAULT_TYPE, vocab_id: int):
    query = update.callback_query
    lang_code = await get_user_language(update, context)
    
    user_id = user_service.get_or_create_user(update.effective_user.id, update.effective_user.full_name, update.effective_user.username)['id']
    item = vocab_service.get_vocab_by_id(vocab_id)
    if not item:
        await query.edit_message_text("Sorry, I couldn't find that word.")
        return
        
    bookmarks = bookmark_service.get_bookmarks_page(user_id, 1, 9999)['items']
    is_bookmarked = any(b['id'] == vocab_id for b in bookmarks)
    
    # --- INTELLIGENT MEANING SELECTION ---
    meaning_to_display = item.get('burmese_meaning') if lang_code == 'my' and item.get('burmese_meaning') else item.get('english', '')
    
    text = (
        f"📖 <b>{item['hanzi']}</b>\n\n"
        f"<b>{t('detail_pinyin', lang_code)}:</b> {item['pinyin_tone']}\n"
        f"<i>{t('detail_meaning', lang_code)}:</i> {meaning_to_display}"
    )

    if item.get('example_hanzi'):
        example_translation_key = "example_burmese" if lang_code == "my" and item.get('example_burmese') else "example_english"
        example_translation = item.get(example_translation_key, "")
        
        translation_label_key = "detail_example_burmese" if example_translation_key == "example_burmese" else "detail_example_english"

        if example_translation:
            text += f"\n\n<b>{t('detail_example_section', lang_code)}</b>\n"
            text += f"<b>{t('detail_example_hanzi', lang_code)}:</b> {item['example_hanzi']}\n"
            text += f"<b>{t('detail_example_pinyin', lang_code)}:</b> {item['example_pinyin']}\n"
            text += f"<b>{t(translation_label_key, lang_code)}:</b> {example_translation}"

    back_callback = context.user_data.get('item_view_back_callback', 'learn:choose_level')
    reply_markup = vocab_item_keyboard(vocab_id, is_bookmarked, back_callback, lang_code)
    
    try:
        await query.edit_message_text(text, parse_mode="HTML", reply_markup=reply_markup)
    except BadRequest as e:
        if "message is not modified" in str(e).lower():
            await query.answer()
        else:
            raise

# ... The rest of the file is correct from the last version.
# Full content is provided below for certainty.

async def show_vocab_item_from_learn(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    vocab_id = int(query.data.split(':')[2])
    page_details = context.user_data.get('current_learn_page', {'level': 1, 'page': 1})
    back_callback = f"learn:vocab:{page_details['level']}:{page_details['page']}"
    context.user_data['item_view_back_callback'] = back_callback
    await show_item_details(update, context, vocab_id)

async def choose_content_type_logic(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    lang_code = await get_user_language(update, context)
    level = int(query.data.split(':')[2])
    context.user_data['current_level'] = level
    text = f"<b>HSK Level {level}</b>\n\n{t('what_to_study', lang_code)}"
    await query.edit_message_text(text, parse_mode="HTML", reply_markup=learn_content_type_keyboard(level, lang_code))

async def choose_content_type(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    level = int(update.callback_query.data.split(':')[2])
    @check_premium_access(level=level)
    async def protected_handler(update, context):
        await choose_content_type_logic(update, context)
    await protected_handler(update, context)

async def choose_level(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    lang_code = await get_user_language(update, context)
    message_text = f"<b>{t('learn_menu_title', lang_code)}</b>\n\n{t('choose_hsk_level', lang_code)}"
    reply_markup = learn_level_keyboard(lang_code)
    
    if update.callback_query:
        await update.callback_query.edit_message_text(message_text, parse_mode="HTML", reply_markup=reply_markup)
    else:
        await update.message.reply_text(message_text, parse_mode="HTML", reply_markup=reply_markup)

async def show_grammar_info(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    lang_code = await get_user_language(update, context)
    level = int(query.data.split(':')[2])
    links = grammar_service.get_links_for_level(level)
    
    if not links:
        message_text = f"<b>HSK {level} {t('grammar', lang_code)}</b>\n\n{t('no_grammar_links', lang_code)}"
        reply_markup = InlineKeyboardMarkup([[InlineKeyboardButton(t("back_button", lang_code), callback_data=f"learn:level:{level}")]])
    else:
        message_text = f"<b>HSK {level} {t('grammar_resources', lang_code)}</b>\n\n{t('helpful_links', lang_code)}"
        reply_markup = grammar_links_keyboard(links, level, lang_code)
    await query.edit_message_text(message_text, parse_mode="HTML", reply_markup=reply_markup)

async def show_vocab_page(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    lang_code = await get_user_language(update, context)
    parts = query.data.split(':')
    level, page = int(parts[2]), int(parts[3])
    context.user_data['current_learn_page'] = {'level': level, 'page': page}
    data = vocab_service.get_vocab_page(level, page)
    
    if not data['items']:
        message_text = f"<b>HSK {level} {t('vocabulary', lang_code)}</b>\n\n{t('no_vocab_found', lang_code)}"
        reply_markup = learn_content_type_keyboard(level, lang_code)
        try:
            await query.edit_message_text(message_text, parse_mode="HTML", reply_markup=reply_markup)
        except BadRequest as e:
            if "Message is not modified" in str(e):
                await query.answer(t('no_vocab_found', lang_code))
            else:
                raise e
        return
    
    text = f"<b>HSK {level} {t('vocabulary', lang_code)}</b> - {t('page', lang_code)} {data['current_page']}/{data['total_pages']}\n\n<i>{t('click_word_for_details', lang_code)}</i>"
    await query.edit_message_text(text, parse_mode="HTML", reply_markup=vocab_list_keyboard(data['items'], level, data['current_page'], data['total_pages'], lang_code))

async def add_to_srs_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    vocab_id = int(query.data.split(':')[2])
    lang_code = await get_user_language(update, context)
    user_id = user_service.get_or_create_user(update.effective_user.id, update.effective_user.full_name, update.effective_user.username)['id']
    srs_service.add_word_to_srs(user_id, vocab_id)
    await query.answer(t('srs_added_alert', lang_code), show_alert=True)