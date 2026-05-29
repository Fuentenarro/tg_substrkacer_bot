import asyncio
import logging
from aiogram import Bot, Dispatcher
from config import BOT_TOKEN
from database import init_db
from handlers import common, add_sub, list_subs, edit_sub
from scheduler import setup_scheduler

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")

async def main():
    if BOT_TOKEN == "YOUR_BOT_TOKEN_HERE":
        logging.error("Please set BOT_TOKEN in config.py or env variables.")
        return

    # Initialize DB
    await init_db()

    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()

    # Register routers
    dp.include_router(common.router)
    dp.include_router(add_sub.router)
    dp.include_router(list_subs.router)
    dp.include_router(edit_sub.router)

    # Setup Scheduler
    scheduler = setup_scheduler(bot)

    logging.info("Bot is starting...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
