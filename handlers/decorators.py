import logging
from functools import wraps
from datetime import datetime
from telegram import Update
from telegram.ext import ContextTypes
from telegram.constants import ChatMemberStatus
from telegram.error import BadRequest
from services import user_service
import config
from keyboards import force_join_keyboard, premium_prompt_keyboard

logger = logging.getLogger(__name__)

def check_channel_membership(func):
    """Decorator to check if a user is in the designated channel."""
    @wraps(func)
    async def wrapped(update: Update, context: ContextTypes.DEFAULT_TYPE, *args, **kwargs):
        if not config.FORCE_JOIN_CHANNEL:
            return await func(update, context, *args, **kwargs)

        user = update.effective_user
        try:
            member = await context.bot.get_chat_member(chat_id=config.FORCE_JOIN_CHANNEL, user_id=user.id)
            if member.status in [ChatMemberStatus.MEMBER, ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.OWNER]:
                return await func(update, context, *args, **kwargs)
        except Exception as e:
            logger.error(f"Error checking channel membership for {user.id} in {config.FORCE_JOIN_CHANNEL}: {e}")
            try:
                await context.bot.send_message(
                    chat_id=list(config.ADMIN_IDS)[0],
                    text=f"⚠️ Bot could not check channel membership. Error: {e}. Please ensure the bot is an admin in {config.FORCE_JOIN_CHANNEL}."
                )
            except Exception as admin_e:
                logger.error(f"Failed to send error notification to admin: {admin_e}")
            return await func(update, context, *args, **kwargs)

        # User is not a member
        text = f"👋 To use this bot, you must first join our channel.\n\nPlease join and then click the 'I have joined' button below."
        keyboard = force_join_keyboard(config.FORCE_JOIN_CHANNEL)

        if update.callback_query:
            try:
                await update.callback_query.edit_message_text(text, reply_markup=keyboard)
            except BadRequest as e:
                if "Message is not modified" in str(e):
                    # User clicked the button again without joining. Just notify them.
                    await update.callback_query.answer("You still need to join the channel.", show_alert=True)
                else:
                    # Re-raise other bad requests
                    raise e
        else:
            await update.message.reply_text(text, reply_markup=keyboard)
        return
    return wrapped

def check_premium_access(level: int):
    """Decorator factory to check for premium access for a given HSK level."""
    def decorator(func):
        @wraps(func)
        async def wrapped(update: Update, context: ContextTypes.DEFAULT_TYPE, *args, **kwargs):
            if level == 1:
                return await func(update, context, *args, **kwargs)

            query = update.callback_query
            user = update.effective_user
            # Pass username to keep user records updated
            user_db = user_service.get_or_create_user(user.id, user.full_name, user.username)

            is_premium_active = False
            # Check if the user has a premium flag set at all
            had_premium_ever = user_db.get('is_premium', 0)
            
            if had_premium_ever and user_db.get('premium_expires_at'):
                expiry_date = datetime.strptime(user_db['premium_expires_at'], '%Y-%m-%d %H:%M:%S')
                if datetime.utcnow() < expiry_date:
                    is_premium_active = True
                else:
                    # Premium has expired. Deactivate it in the DB.
                    # We only do this if the flag is still active to avoid unnecessary DB writes.
                    if had_premium_ever:
                        user_service.deactivate_premium(user_db['id'])
            
            if is_premium_active:
                return await func(update, context, *args, **kwargs)
            else:
                # User is not premium or has just expired
                if had_premium_ever: # They had premium, but it expired
                    prompt_text = "⏳ Your premium membership has expired. Please use a new key to renew your access."
                else: # They never had premium
                    prompt_text = (
                        "💎 **Premium Feature**\n\n"
                        f"Access to HSK Level {level} is a premium feature.\n\n"
                        "Activate your membership to unlock all levels!"
                    )

                try:
                    await query.edit_message_text(
                        prompt_text,
                        parse_mode="Markdown",
                        reply_markup=premium_prompt_keyboard(context.user_data.get('current_level', 2))
                    )
                except BadRequest as e:
                    if "Message is not modified" in str(e):
                        await query.answer("Please activate a new key to continue.", show_alert=True)
                    else:
                        raise e
            return
        return wrapped
    return decorator