import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN environment variable not set!")

ADMIN_IDS_STR = os.getenv("ADMIN_IDS", "")
try:
    ADMIN_IDS = {int(admin_id.strip()) for admin_id in ADMIN_IDS_STR.split(',')}
except (ValueError, AttributeError):
    print("Warning: ADMIN_IDS is not set or invalid. Admin features will be disabled.")
    ADMIN_IDS = set()

DB_PATH = os.getenv("DB_PATH", "data/db.sqlite3")
DEFAULT_LEVEL = int(os.getenv("DEFAULT_LEVEL", 1))
UI_LANG = os.getenv("UI_LANG", "en")

# --- NEW IN PHASE 2 ---
# Hour of the day (0-23) in UTC to send daily reminders. 8 = 8 AM UTC.
REMINDER_HOUR_UTC = int(os.getenv("REMINDER_HOUR_UTC", 8))

# --- NEW FOR PREMIUM & FORCE JOIN ---
FORCE_JOIN_CHANNEL = os.getenv("FORCE_JOIN_CHANNEL")
BOT_USERNAME = os.getenv("BOT_USERNAME")
if not FORCE_JOIN_CHANNEL:
    print("Warning: FORCE_JOIN_CHANNEL is not set. Force join feature will be disabled.")
if not BOT_USERNAME:
    print("Warning: BOT_USERNAME is not set. Force join feature may not work correctly.")


# Ensure the data directory exists
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)