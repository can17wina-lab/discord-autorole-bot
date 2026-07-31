import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
GUILD_ID = int(os.getenv("GUILD_ID", "0"))

DOUBLE_BOOST_ROLE_ID = int(os.getenv("DOUBLE_BOOST_ROLE_ID", "0"))
STATUS_ROLE_ID = int(os.getenv("STATUS_ROLE_ID", "0"))
TAG_ROLE_ID = int(os.getenv("TAG_ROLE_ID", "0"))

STATUS_TEXT = os.getenv("STATUS_TEXT", "discord.gg/wocss").lower()
SERVER_TAG = os.getenv("SERVER_TAG", "wocss").lower()
