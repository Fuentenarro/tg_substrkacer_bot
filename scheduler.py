import asyncio
import logging
from datetime import datetime
from dateutil.relativedelta import relativedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler
import pytz
from config import TIMEZONE
from database import get_active_subscriptions, update_start_date

logger = logging.getLogger(__name__)

async def check_subscriptions_and_notify(bot):
    logger.info("Running daily subscription check...")
    tz = pytz.timezone(TIMEZONE)
    today = datetime.now(tz).date()
    
    subs = await get_active_subscriptions()
    for sub in subs:
        start_date = datetime.strptime(sub['start_date'], "%Y-%m-%d").date()
        days_until = (start_date - today).days
        
        if days_until == sub['notify_days']:
            # Send notification
            period_str = {"month": "месяц", "year": "год", "week": "неделю"}.get(sub['period'], sub['period'])
            msg = f"🔔 Напоминание!\nЧерез {days_until} д. будет списание за **{sub['name']}**.\n" \
                  f"Сумма: {sub['cost']} ₽ / {period_str}\n"
            if sub['card_note']:
                msg += f"💳 С карты: {sub['card_note']}"
            
            try:
                await bot.send_message(sub['user_id'], msg, parse_mode="Markdown")
                logger.info(f"Notification sent to {sub['user_id']} for {sub['name']}")
            except Exception as e:
                logger.error(f"Failed to send notification to {sub['user_id']}: {e}")
                
        elif days_until <= 0:
            # Sub date has passed (or is today), bump it to the next period
            new_date = start_date
            if sub['period'] == 'month':
                new_date = start_date + relativedelta(months=1)
            elif sub['period'] == 'year':
                new_date = start_date + relativedelta(years=1)
            elif sub['period'] == 'week':
                new_date = start_date + relativedelta(weeks=1)
            else:
                new_date = start_date + relativedelta(months=1) # Fallback
                
            await update_start_date(sub['id'], new_date.isoformat())
            logger.info(f"Updated start_date for sub {sub['id']} ({sub['name']}) to {new_date}")

def setup_scheduler(bot):
    scheduler = AsyncIOScheduler(timezone=TIMEZONE)
    # Run every day at 12:00
    scheduler.add_job(check_subscriptions_and_notify, 'cron', hour=12, minute=0, args=[bot])
    scheduler.start()
    return scheduler
