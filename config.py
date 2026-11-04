import os
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
# You will get this ID by adding the bot to a group and checking updates
RESPONDER_GROUP_ID = int(os.getenv("RESPONDER_GROUP_ID", "0")) 