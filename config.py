import os
from dotenv import load_dotenv

load_dotenv() # Загружаем переменные из .env файла

BOT_TOKEN = os.getenv("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
DB_PATH = os.getenv("DB_PATH", "subs.db")
TIMEZONE = "Europe/Moscow"
