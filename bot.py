# bot.py

import logging
from telegram import Update
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler, ContextTypes,
    MessageHandler, filters, ConversationHandler
)
from telegram.error import BadRequest
from datetime import time, timedelta
import config
from data_access.db import init_db
from services import user_service, srs_service
from handlers import main_menu, admin, learn, profile, common, review, bookmarks, search, premium, settings
from handlers.states import (
    SEARCH_CHOOSE_TYPE, SEARCH_GET_QUERY, SEARCH_VIEW_RESULTS,
    PREMIUM_SHOW_PROMPT, PREMIUM_GET_KEY
)
from handlers.filters import main_menu_universal_filter
from utils.localization import t
from utils.bot_utils import get_user_language


logging.basicConfig(format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO)
logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)

async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    if isinstance(context.error, BadRequest) and ("Query is too old" in str(context.error) or "message is not modified" in str(context.error).lower()):
        logger.warning(f"Suppressing a non-critical BadRequest: {context.error}")
        return
    logger.error("Exception while handling an update:", exc_info=context.error)

async def send_daily_reminders(context: ContextTypes.DEFAULT_TYPE):
    user_ids = user_service.get_all_user_ids()
    logger.info(f"Running daily reminder job for {len(user_ids)} users.")
    for tg_id in user_ids:
        try:
            user_db = user_service.get_user_by_tg_id(tg_id)
            if user_db and srs_service.get_due_card_count(user_db['id']) > 0:
                await context.bot.send_message(chat_id=tg_id, text="👋 Good morning! You have reviews waiting.")
        except Exception as e:
            logger.error(f"Failed to send reminder to user {tg_id}: {e}")
            
async def check_premium_expiry_warning(context: ContextTypes.DEFAULT_TYPE): pass
async def send_expiry_notifications(context: ContextTypes.DEFAULT_TYPE): pass

# NEW: Handler for unknown text messages
async def unknown_text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang_code = await get_user_language(update, context)
    await update.message.reply_text(t('unknown_command', lang_code))

def main() -> None:
    init_db()
    application = Application.builder().token(config.BOT_TOKEN).build()
    
    application.job_queue.run_daily(send_daily_reminders, time=time(hour=config.REMINDER_HOUR_UTC, minute=0))
    application.job_queue.run_repeating(check_premium_expiry_warning, interval=timedelta(minutes=1), first=10)
    application.job_queue.run_repeating(send_expiry_notifications, interval=timedelta(minutes=1), first=15)
    
    main_conv_handler = ConversationHandler(
        entry_points=[
            # CORRECTED: Entry point is now specific to main menu buttons
            MessageHandler(main_menu_universal_filter, main_menu.text_router),
            CallbackQueryHandler(premium.start_activation, pattern="^premium:activate_start$")
        ],
        states={
            # Search States
            SEARCH_CHOOSE_TYPE: [CallbackQueryHandler(search.prompt_for_query, pattern="^search:type:")],
            SEARCH_GET_QUERY: [MessageHandler(filters.TEXT & ~filters.COMMAND, search.perform_search)],
            SEARCH_VIEW_RESULTS: [
                CallbackQueryHandler(search.prompt_for_query, pattern="^search:again:"),
                CallbackQueryHandler(search.restart_search_flow, pattern="^search:start$")
            ],
            # Premium Activation States
            PREMIUM_SHOW_PROMPT: [CallbackQueryHandler(premium.prompt_for_key, pattern="^premium:prompt_for_key$")],
            PREMIUM_GET_KEY: [MessageHandler(filters.TEXT & ~filters.COMMAND, premium.process_key)],
        },
        fallbacks=[CommandHandler("cancel", common.cancel)],
        allow_reentry=True
    )
    
    # --- HANDLER REGISTRATION ORDER (CRITICAL) ---
    # 1. Admin Conversation Handlers must be registered FIRST to have priority
    application.add_handler(admin.upload_conv_handler)
    application.add_handler(admin.add_grammar_conv_handler)
    application.add_handler(admin.keys_conv_handler)
    application.add_handler(admin.broadcast_conv_handler)
    
    # 2. Add the Master User Conversation Handler
    application.add_handler(main_conv_handler)
    
    # 3. Command Handlers
    application.add_handler(CommandHandler("start", main_menu.start))
    application.add_handler(CommandHandler("help", common.help_command))
    application.add_handler(CommandHandler("cancel", common.cancel))
    application.add_handler(CommandHandler("admin", admin.admin_menu))

    # 4. All other Callback Query Handlers (for buttons outside conversations)
    application.add_handler(CallbackQueryHandler(settings.set_language, pattern="^settings:lang:"))
    application.add_handler(CallbackQueryHandler(settings.start_settings, pattern="^settings:menu$"))
    application.add_handler(CallbackQueryHandler(main_menu.handle_join_check, pattern="^user:check_join$"))
    application.add_handler(CallbackQueryHandler(main_menu.show_main_menu_from_callback, pattern="^main:menu$"))
    
    application.add_handler(CallbackQueryHandler(learn.choose_level, pattern="^learn:choose_level$"))
    application.add_handler(CallbackQueryHandler(learn.choose_content_type, pattern=r"^learn:level:\d+$"))
    application.add_handler(CallbackQueryHandler(learn.show_grammar_info, pattern=r"^learn:grammar:\d+$"))
    application.add_handler(CallbackQueryHandler(learn.show_vocab_page, pattern=r"^learn:(vocab|page):\d+:\d+"))
    application.add_handler(CallbackQueryHandler(learn.show_vocab_item_from_learn, pattern=r"^learn:item:\d+$"))
    application.add_handler(CallbackQueryHandler(learn.add_to_srs_callback, pattern=r"^srs:add:\d+$"))
    
    async def show_item_from_search(update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        try: await query.answer()
        except BadRequest: pass
        vocab_id = int(query.data.split(':')[2])
        context.user_data['item_view_back_callback'] = "search:start"
        await learn.show_item_details(update, context, vocab_id)
    application.add_handler(CallbackQueryHandler(show_item_from_search, pattern=r"^search:item:\d+$"))
    
    application.add_handler(CallbackQueryHandler(bookmarks.add_or_remove_bookmark_callback, pattern=r"^bookmark:(add|remove):\d+:.*$"))
    application.add_handler(CallbackQueryHandler(bookmarks.show_bookmarks_page, pattern=r"^bookmark:page:(\d+)?$"))
    application.add_handler(CallbackQueryHandler(bookmarks.practice_bookmarks, pattern="^bookmark:practice$"))
    application.add_handler(CallbackQueryHandler(bookmarks.view_bookmark_item, pattern=r"^bookmark:view:\d+:\d+$"))
    application.add_handler(CallbackQueryHandler(bookmarks.remove_bookmark_from_list, pattern=r"^bookmark:removepage:\d+:\d+$"))
    
    # Review Handlers
    application.add_handler(CallbackQueryHandler(review.stop_review, pattern="^review:stop$"))
    application.add_handler(CallbackQueryHandler(review.navigate_review, pattern=r"^review:nav:\d+$"))
    application.add_handler(CallbackQueryHandler(review.show_answer, pattern=r"^review:answer:\d+:\d+$"))
    application.add_handler(CallbackQueryHandler(review.grade_card, pattern=r"^review:grade:\d+:\d+:\d$"))
    application.add_handler(CallbackQueryHandler(review.delete_card, pattern=r"^review:delete:\d+:\d+$"))

    # Admin Handlers (Callbacks that are not part of conversations)
    application.add_handler(CallbackQueryHandler(admin.admin_menu, pattern="^admin:menu$"))
    application.add_handler(CallbackQueryHandler(admin.download_database, pattern="^admin:backup_db$"))
    application.add_handler(CallbackQueryHandler(admin.show_user_list, pattern=r"^admin:users_menu:\d+$"))
    application.add_handler(CallbackQueryHandler(admin.show_user_details, pattern=r"^admin:user_view:\d+$"))
    application.add_handler(CallbackQueryHandler(admin.toggle_user_ban, pattern=r"^admin:user_(ban|unban):\d+:\d+$"))
    application.add_handler(CallbackQueryHandler(admin.keys_menu, pattern="^admin:keys_menu$"))
    application.add_handler(CallbackQueryHandler(admin.show_keys_list, pattern=r"^admin:keys_view:\d+$"))
    application.add_handler(CallbackQueryHandler(admin.manage_grammar_links, pattern="^admin:grammar_menu$"))
    application.add_handler(CallbackQueryHandler(admin.manage_grammar_add_info, pattern="^admin:grammar_add_info$"))
    application.add_handler(CallbackQueryHandler(admin.select_level_for_delete, pattern="^admin:grammar_delete_level_select$"))
    application.add_handler(CallbackQueryHandler(admin.list_links_for_deletion, pattern=r"^admin:grammar_list_delete:\d+$"))
    application.add_handler(CallbackQueryHandler(admin.delete_grammar_link_confirm, pattern=r"^admin:grammar_delete_confirm:\d+:\d+$"))

    # 5. NEW: Add the fallback text handler at the very end.
    # This will only be triggered if no other handler (conversation or command) processes the text.
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, unknown_text_handler))
    
    application.add_error_handler(error_handler)

    logger.info("Bot is starting...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()