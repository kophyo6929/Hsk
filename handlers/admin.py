# handlers/admin.py

import os
import logging
import asyncio
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ContextTypes,
    ConversationHandler,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters
)
from config import ADMIN_IDS, DB_PATH
from services import vocab_service, grammar_service, user_service, premium_service
from keyboards import (
    admin_menu_keyboard, admin_grammar_menu_keyboard, admin_grammar_level_select_keyboard,
    admin_grammar_delete_list_keyboard, admin_user_list_keyboard, admin_user_details_keyboard,
    admin_keys_menu_keyboard, admin_keys_list_keyboard, admin_broadcast_confirm_keyboard
)
from .common import cancel
from . import main_menu
from utils.bot_utils import get_user_language

logger = logging.getLogger(__name__)

# States
VOCAB_CHOOSE_LEVEL, VOCAB_UPLOAD_FILE = range(2)
GRAMMAR_CHOOSE_LEVEL, GET_BUTTON_TEXT, GET_URL = range(2, 5)
KEYS_GET_TYPE, KEYS_GET_COUNT = range(5, 7)
GETTING_BROADCAST_MESSAGE, CONFIRMING_BROADCAST = range(7, 9)

def admin_only(func):
    async def wrapped(update: Update, context: ContextTypes.DEFAULT_TYPE, *args, **kwargs):
        user_id = update.effective_user.id
        if user_id not in ADMIN_IDS:
            if update.callback_query:
                await update.callback_query.answer("Sorry, this action is for admins only.", show_alert=True)
            return
        return await func(update, context, *args, **kwargs)
    return wrapped

@admin_only
async def admin_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = "👑 *Admin Panel*\n\nWelcome, master."
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(text, parse_mode="Markdown", reply_markup=admin_menu_keyboard())
    else:
        await update.message.reply_text(text, parse_mode="Markdown", reply_markup=admin_menu_keyboard())

# --- DATABASE DOWNLOAD HANDLER ---
@admin_only
async def download_database(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer("Preparing database backup...")
    try:
        caption = f"Database backup from {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        await context.bot.send_document(
            chat_id=update.effective_chat.id,
            document=DB_PATH,
            caption=caption
        )
    except FileNotFoundError:
        logger.error(f"Database file not found at {DB_PATH}")
        await query.message.reply_text(f"❌ Error: Database file not found on the server at path: `{DB_PATH}`", parse_mode="Markdown")
    except Exception as e:
        logger.error(f"Failed to send database backup: {e}")
        await query.message.reply_text(f"❌ An error occurred while sending the database: {e}")

# --- USER MANAGEMENT ---
def is_premium_active(user: dict) -> bool:
    if not user.get('is_premium'): return False
    if not user.get('premium_expires_at'): return False
    expiry_date = datetime.strptime(user['premium_expires_at'], '%Y-%m-%d %H:%M:%S')
    return datetime.utcnow() < expiry_date

@admin_only
async def show_user_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    page = int(query.data.split(':')[-1])
    data = user_service.get_all_users_paginated(page=page)
    
    processed_users = []
    for user in data['items']:
        user_dict = dict(user)
        user_dict['is_premium_active'] = is_premium_active(user_dict)
        processed_users.append(user_dict)
    
    text = f"👥 User Management (Page {data['current_page']}/{data['total_pages']})"
    reply_markup = admin_user_list_keyboard(processed_users, data['current_page'], data['total_pages'])
    await query.edit_message_text(text, reply_markup=reply_markup)

@admin_only
async def show_user_details(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    tg_id = int(query.data.split(':')[-1])

    page = context.user_data.get('admin_user_list_page', 1)
    user = user_service.get_user_by_tg_id(tg_id)
    if not user:
        await query.edit_message_text("User not found.", reply_markup=admin_menu_keyboard())
        return
    
    user_is_premium = is_premium_active(user)
    username_text = f"@{user['username']}" if user['username'] else "Not set"

    expiry_text = "N/A"
    if user['premium_expires_at']:
        expiry_date = datetime.strptime(user['premium_expires_at'], '%Y-%m-%d %H:%M:%S')
        expiry_text = expiry_date.strftime('%Y-%m-%d %H:%M')
        if not user_is_premium:
            expiry_text += " (Expired)"

    text = (
        f"👤 **User Details**\n\n"
        f"**Display Name:** `{user['name'] or 'N/A'}`\n"
        f"**Username:** {username_text}\n"
        f"**TG ID:** `{user['tg_id']}` ([Contact](tg://user?id={user['tg_id']}))\n"
        f"**Joined:** {user['created_at'][:10]}\n\n"
        f"**Status:** {'Banned ⛔' if user['is_banned'] else 'Active ✅'}\n"
        f"**Premium:** {'Yes 👑' if user_is_premium else 'No'}\n"
        f"**Expires:** {expiry_text}"
    )
    reply_markup = admin_user_details_keyboard(tg_id, user['is_banned'], page)
    await query.edit_message_text(text, parse_mode="Markdown", reply_markup=reply_markup)
    context.user_data['admin_current_user_page'] = page

@admin_only
async def toggle_user_ban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    _, action_with_prefix, tg_id_str, page_str = query.data.split(':')
    action = action_with_prefix.replace('user_', '')
    tg_id, page = int(tg_id_str), int(page_str)
    is_banned = (action == "ban")
    user_service.ban_unban_user(tg_id, is_banned)
    await query.answer(f"User has been {'banned' if is_banned else 'unbanned'}.", show_alert=True)
    query.data = f"admin:user_view:{tg_id}"
    context.user_data['admin_user_list_page'] = page
    await show_user_details(update, context)

# --- KEY MANAGEMENT ---
@admin_only
async def show_keys_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    page = int(query.data.split(':')[-1])
    data = premium_service.get_all_keys_paginated(page=page)
    text = f"📊 **Generated Keys** (Page {data['current_page']}/{data['total_pages']})"
    if not data['items']: text += "\n\nNo keys have been generated yet."
    reply_markup = admin_keys_list_keyboard(data['items'], data['current_page'], data['total_pages'])
    await query.edit_message_text(text, parse_mode="Markdown", reply_markup=reply_markup)

@admin_only
async def keys_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    text = "🔑 **Premium Key Generation**\n\nUse this tool to generate activation keys for users."
    await query.edit_message_text(text, parse_mode="Markdown", reply_markup=admin_keys_menu_keyboard())

@admin_only
async def start_key_generation(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    prompt_text = (
        "Please enter the duration for the keys. Valid options are:\n"
        "`7DAY`, `1MINUTE`, `1MONTH`, `3MONTH`, `6MONTH`, `12MONTH`, `LIFETIME`"
    )
    await query.edit_message_text(prompt_text, parse_mode="Markdown")
    return KEYS_GET_TYPE

async def get_key_type(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    duration_type = update.message.text.upper().strip()
    valid_types = ['7DAY', '1MINUTE', '1MONTH', '3MONTH', '6MONTH', '12MONTH', 'LIFETIME']
    if duration_type not in valid_types:
        await update.message.reply_text("Invalid duration. Please use one of the specified types.")
        return KEYS_GET_TYPE
    context.user_data['key_gen_type'] = duration_type
    await update.message.reply_text(f"Duration set to **{duration_type}**. How many keys should I generate? (Enter a number 1-50)", parse_mode="Markdown")
    return KEYS_GET_COUNT

async def get_key_count_and_generate(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    try:
        count = int(update.message.text.strip())
        if not 1 <= count <= 50: raise ValueError
    except (ValueError, TypeError):
        await update.message.reply_text("Invalid number. Please enter a number between 1 and 50.")
        return KEYS_GET_COUNT
    duration_type = context.user_data['key_gen_type']
    await update.message.reply_text(f"Generating {count} keys of type {duration_type}... please wait.")
    keys = premium_service.generate_keys(duration_type, count)
    if keys:
        keys_text = "\n".join(f"`{key}`" for key in keys)
        message = f"✅ **Successfully Generated {len(keys)} Keys:**\n\n{keys_text}"
        await update.message.reply_text(message, parse_mode="Markdown")
    else:
        await update.message.reply_text("❌ Failed to generate keys.")
    context.user_data.clear()
    return ConversationHandler.END

keys_conv_handler = ConversationHandler(
    entry_points=[CallbackQueryHandler(start_key_generation, pattern="^admin:keys_generate_start$")],
    states={
        KEYS_GET_TYPE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_key_type)],
        KEYS_GET_COUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_key_count_and_generate)],
    },
    fallbacks=[CommandHandler("cancel", cancel)],
)

# --- VOCAB UPLOAD ---
async def upload_vocab_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    keyboard = [
        [InlineKeyboardButton(f"HSK {i}", callback_data=f"admin_level_{i}") for i in range(1, 4)],
        [InlineKeyboardButton(f"HSK {i}", callback_data=f"admin_level_{i}") for i in range(4, 7)],
        [InlineKeyboardButton("Cancel", callback_data="admin_cancel_vocab")]
    ]
    await query.edit_message_text("Choose the HSK level for the vocabulary file:", reply_markup=InlineKeyboardMarkup(keyboard))
    return VOCAB_CHOOSE_LEVEL

async def choose_level_for_upload(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    level = int(query.data.split('_')[-1])
    context.user_data['upload_level'] = level
    await query.edit_message_text(f"Selected HSK Level {level}. Now, please send the XLSX or CSV file.")
    return VOCAB_UPLOAD_FILE

async def handle_vocab_file(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    level = context.user_data.get('upload_level')
    document = update.message.document
    file = await context.bot.get_file(document.file_id)
    file_path = os.path.join("data", document.file_name)
    await file.download_to_drive(file_path)
    result = vocab_service.process_vocab_file(file_path, level, update.effective_user.id)
    os.remove(file_path)
    if "error" in result:
        await update.message.reply_text(f"An error occurred: {result['error']}")
    else:
        await update.message.reply_text(f"✅ Import Complete for HSK Level {level}\n\nNew Version: {result['new_version']}\nProcessed: {result['inserted']} words\nSkipped: {result['skipped']} words", parse_mode="Markdown")
    context.user_data.pop('upload_level', None)
    return ConversationHandler.END

async def cancel_vocab_upload(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("Vocabulary upload cancelled.")
    context.user_data.clear()
    return ConversationHandler.END

upload_conv_handler = ConversationHandler(
    entry_points=[CallbackQueryHandler(upload_vocab_start, pattern="^admin:upload_vocab$")],
    states={
        VOCAB_CHOOSE_LEVEL: [CallbackQueryHandler(choose_level_for_upload, pattern="^admin_level_")],
        VOCAB_UPLOAD_FILE: [MessageHandler(filters.Document.ALL, handle_vocab_file)]
    },
    fallbacks=[
        CallbackQueryHandler(cancel_vocab_upload, pattern="^admin_cancel_vocab$"), 
        CommandHandler("cancel", cancel)
    ],
    per_message=False
)

# --- GRAMMAR MANAGEMENT ---
@admin_only
async def manage_grammar_links(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("<b>Grammar Link Management</b>\n\nChoose an option below:", parse_mode="HTML", reply_markup=admin_grammar_menu_keyboard())

@admin_only
async def manage_grammar_add_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("To add a new grammar link, please use the command:\n<code>/add_grammar_link</code>\n\nThen follow the prompts.", parse_mode="HTML", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("« Back", callback_data="admin:grammar_menu")]]))

@admin_only
async def select_level_for_delete(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("Please select the HSK level to view and delete grammar links from:", reply_markup=admin_grammar_level_select_keyboard())

@admin_only
async def list_links_for_deletion(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    level = int(query.data.split(':')[-1])
    links = grammar_service.get_links_for_level(level)
    if not links:
        await query.edit_message_text(f"There are no grammar links for HSK Level {level} to delete.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("« Back to Level Select", callback_data="admin:grammar_delete_level_select")]]))
    else:
        await query.edit_message_text(f"<b>Delete Links for HSK {level}</b>\n\nClick a link below to permanently delete it:", parse_mode="HTML", reply_markup=admin_grammar_delete_list_keyboard(links, level))

@admin_only
async def delete_grammar_link_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    _, _, link_id_str, level_str = query.data.split(':')
    link_id, level = int(link_id_str), int(level_str)
    grammar_service.delete_link(link_id)
    await query.answer("✅ Link deleted successfully!", show_alert=True)
    context.callback_query = query
    context.callback_query.data = f"admin:grammar_list_delete:{level}"
    await list_links_for_deletion(update, context)

@admin_only
async def add_grammar_link_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.message.reply_text("Let's add a new grammar link. Which HSK level is this for? (Enter a number from 1-6)")
    return GRAMMAR_CHOOSE_LEVEL

async def get_grammar_level(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    try:
        level = int(update.message.text)
        if not 1 <= level <= 6: raise ValueError
        context.user_data['grammar_link_level'] = level
        await update.message.reply_text("Great. Now, what should the button text be? (e.g., Chinese Grammar Wiki)")
        return GET_BUTTON_TEXT
    except (ValueError, TypeError):
        await update.message.reply_text("Invalid level. Please enter a number between 1 and 6.")
        return GRAMMAR_CHOOSE_LEVEL

async def get_button_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data['grammar_link_text'] = update.message.text
    await update.message.reply_text("Perfect. Finally, please paste the full URL (it must start with http:// or https://).")
    return GET_URL

async def get_url_and_save(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    url = update.message.text
    if not (url.startswith('http://') or url.startswith('https://')):
        await update.message.reply_text("That doesn't look like a valid URL. Please try again.")
        return GET_URL
    level, text = context.user_data['grammar_link_level'], context.user_data['grammar_link_text']
    grammar_service.add_link(level, text, url)
    await update.message.reply_text(f"✅ Success! The grammar link '{text}' has been added for HSK Level {level}.")
    context.user_data.clear()
    return ConversationHandler.END

add_grammar_conv_handler = ConversationHandler(
    entry_points=[CommandHandler("add_grammar_link", add_grammar_link_start)],
    states={
        GRAMMAR_CHOOSE_LEVEL: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_grammar_level)],
        GET_BUTTON_TEXT: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_button_text)],
        GET_URL: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_url_and_save)],
    },
    fallbacks=[CommandHandler("cancel", cancel)],
    per_message=False
)

# --- BROADCASTING ---
@admin_only
async def start_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("Please send the message you want to broadcast. It can be text, an image, or any other media.")
    return GETTING_BROADCAST_MESSAGE

async def get_broadcast_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    lang_code = await get_user_language(update, context)
    context.user_data['broadcast_message'] = update.message
    
    await update.message.reply_text("--- PREVIEW ---")
    await context.bot.copy_message(chat_id=update.effective_chat.id, from_chat_id=update.message.chat_id, message_id=update.message.message_id)
    
    user_count = len(user_service.get_all_user_ids())
    await update.message.reply_text(
        f"This message will be sent to approximately {user_count} users. Are you sure you want to proceed?",
        reply_markup=admin_broadcast_confirm_keyboard(lang_code)
    )
    return CONFIRMING_BROADCAST

@admin_only
async def send_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("Broadcasting message... please wait. This may take a while.")
    
    broadcast_message = context.user_data.get('broadcast_message')
    if not broadcast_message:
        await query.edit_message_text("Error: Could not find the message to broadcast. Please start again.")
        return ConversationHandler.END

    user_ids = user_service.get_all_user_ids()
    sent_count = 0
    failed_count = 0
    
    for tg_id in user_ids:
        try:
            await broadcast_message.copy(chat_id=tg_id)
            sent_count += 1
        except Exception as e:
            logger.warning(f"Failed to send broadcast to user {tg_id}: {e}")
            failed_count += 1
        await asyncio.sleep(0.1) # Avoid hitting API rate limits

    await query.edit_message_text(
        f"✅ Broadcast Complete!\n\n"
        f"Successfully sent to: {sent_count} users\n"
        f"Failed to send to: {failed_count} users"
    )
    context.user_data.clear()
    return ConversationHandler.END

@admin_only
async def cancel_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("Broadcast cancelled.")
    context.user_data.clear()
    return ConversationHandler.END

broadcast_conv_handler = ConversationHandler(
    entry_points=[CallbackQueryHandler(start_broadcast, pattern="^admin:broadcast_start$")],
    states={
        GETTING_BROADCAST_MESSAGE: [MessageHandler(filters.ALL & ~filters.COMMAND, get_broadcast_message)],
        CONFIRMING_BROADCAST: [
            CallbackQueryHandler(send_broadcast, pattern="^admin:broadcast:send$"),
            CallbackQueryHandler(cancel_broadcast, pattern="^admin:broadcast:cancel$")
        ]
    },
    fallbacks=[CommandHandler("cancel", cancel)],
)