import aiosqlite
import logging
from config import DB_PATH

logger = logging.getLogger(__name__)

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute('''
            CREATE TABLE IF NOT EXISTS subscriptions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                cost REAL NOT NULL,
                start_date TEXT NOT NULL,
                period TEXT NOT NULL,
                tags TEXT,
                card_note TEXT,
                status TEXT DEFAULT 'active',
                notify_days INTEGER DEFAULT 1
            )
        ''')
        await db.commit()
        logger.info("Database initialized.")

async def add_subscription(user_id, name, cost, start_date, period, tags, card_note):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute('''
            INSERT INTO subscriptions (user_id, name, cost, start_date, period, tags, card_note)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (user_id, name, cost, start_date, period, tags, card_note))
        await db.commit()

async def get_subscriptions(user_id, status=None):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        query = "SELECT * FROM subscriptions WHERE user_id = ?"
        params = [user_id]
        if status:
            query += " AND status = ?"
            params.append(status)
        query += " ORDER BY start_date ASC"
        async with db.execute(query, params) as cursor:
            return await cursor.fetchall()

async def delete_subscription(sub_id, user_id):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM subscriptions WHERE id = ? AND user_id = ?", (sub_id, user_id))
        await db.commit()

async def update_status(sub_id, user_id, status):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE subscriptions SET status = ? WHERE id = ? AND user_id = ?", (status, sub_id, user_id))
        await db.commit()

async def get_active_subscriptions():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM subscriptions WHERE status = 'active'") as cursor:
            return await cursor.fetchall()

async def update_start_date(sub_id, new_date):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE subscriptions SET start_date = ? WHERE id = ?", (new_date, sub_id))
        await db.commit()

async def update_notify_days(sub_id, user_id, days):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE subscriptions SET notify_days = ? WHERE id = ? AND user_id = ?", (days, sub_id, user_id))
        await db.commit()

async def get_subscription(sub_id, user_id):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM subscriptions WHERE id = ? AND user_id = ?", (sub_id, user_id)) as cursor:
            return await cursor.fetchone()

async def update_subscription_field(sub_id, user_id, field, value):
    allowed_fields = ['name', 'cost', 'start_date', 'period', 'tags', 'card_note']
    if field not in allowed_fields:
        return
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(f"UPDATE subscriptions SET {field} = ? WHERE id = ? AND user_id = ?", (value, sub_id, user_id))
        await db.commit()

