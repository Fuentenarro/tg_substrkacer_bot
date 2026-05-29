from aiogram import Router, F
from aiogram.filters import StateFilter
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.state import any_state
from aiogram.fsm.context import FSMContext
from database import get_subscriptions, delete_subscription, update_status, update_notify_days
from datetime import datetime

router = Router()

def sub_action_keyboard(sub_id, status, notify_days):
    buttons = []
    
    # Edit button
    buttons.append([InlineKeyboardButton(text="✏️ Редактировать", callback_data=f"edit_sub_{sub_id}")])
    
    if status == 'active':
        buttons.append([InlineKeyboardButton(text="⏸ Отменить (остановить продление)", callback_data=f"cancel_sub_{sub_id}")])
    else:
        buttons.append([InlineKeyboardButton(text="▶️ Возобновить", callback_data=f"resume_sub_{sub_id}")])
    
    # Notify days settings
    notify_row = []
    for days in [1, 3, 7]:
        text = f"🔔 {days} д." if notify_days == days else f"{days} д."
        notify_row.append(InlineKeyboardButton(text=text, callback_data=f"notify_{sub_id}_{days}"))
    buttons.append(notify_row)
    
    buttons.append([InlineKeyboardButton(text="🗑 Удалить полностью", callback_data=f"delete_sub_{sub_id}")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

@router.message(F.text == "📋 Мои подписки", StateFilter(any_state))
async def list_subscriptions(message: Message, state: FSMContext):
    await state.clear()
    subs = await get_subscriptions(message.chat.id)
    if not subs:
        await message.answer("У вас пока нет добавленных подписок. Нажмите '➕ Добавить подписку', чтобы начать.")
        return

    active_count = 0
    total_cost_year = 0.0
    total_cost_month = 0.0

    for s in subs:
        if s['status'] == 'active':
            active_count += 1
            cost = s['cost']
            period = s['period']
            
            if period == 'year':
                total_cost_year += cost
                total_cost_month += cost / 12
            elif period == 'month':
                total_cost_year += cost * 12
                total_cost_month += cost
            elif period == 'week':
                total_cost_year += cost * 52
                total_cost_month += (cost * 52) / 12

    await message.answer(
        f"📊 Активных подписок: {active_count}\n"
        f"💸 Расход в месяц: ~{total_cost_month:.2f} ₽\n"
        f"💰 Расход в год: ~{total_cost_year:.2f} ₽\n\n"
        f"Выберите подписку для управления:"
    )

    for sub in subs:
        status_emoji = "✅" if sub['status'] == 'active' else "⏸ (Отменена)"
        tags = f" {sub['tags']}" if sub['tags'] else ""
        note = f"\n💳 Карта: {sub['card_note']}" if sub['card_note'] else ""
        period_str = {"month": "мес.", "year": "год", "week": "нед."}.get(sub['period'], sub['period'])
        
        start_date_obj = datetime.strptime(sub['start_date'], "%Y-%m-%d").date()
        display_date = start_date_obj.strftime("%d.%m.%Y")
        
        text = f"{status_emoji} **{sub['name']}**{tags}\n" \
               f"Стоимость: {sub['cost']} ₽ / {period_str}\n" \
               f"Дата списания: {display_date}{note}"
               
        await message.answer(text, parse_mode="Markdown", reply_markup=sub_action_keyboard(sub['id'], sub['status'], sub['notify_days']))

@router.callback_query(F.data.startswith("cancel_sub_"))
async def cancel_sub_handler(callback: CallbackQuery):
    sub_id = int(callback.data.split("_")[2])
    await update_status(sub_id, callback.message.chat.id, 'cancelled')
    await callback.message.edit_text(callback.message.text.replace("✅", "⏸ (Отменена)"), reply_markup=sub_action_keyboard(sub_id, 'cancelled', 1)) # Default 1 to pass args
    await callback.answer("Подписка переведена в статус отмененной.")

@router.callback_query(F.data.startswith("resume_sub_"))
async def resume_sub_handler(callback: CallbackQuery):
    sub_id = int(callback.data.split("_")[2])
    await update_status(sub_id, callback.message.chat.id, 'active')
    await callback.message.edit_text(callback.message.text.replace("⏸ (Отменена)", "✅"), reply_markup=sub_action_keyboard(sub_id, 'active', 1))
    await callback.answer("Подписка снова активна.")

@router.callback_query(F.data.startswith("delete_sub_"))
async def delete_sub_handler(callback: CallbackQuery):
    sub_id = int(callback.data.split("_")[2])
    await delete_subscription(sub_id, callback.message.chat.id)
    await callback.message.edit_text("🗑 Подписка удалена.")
    await callback.answer()

@router.callback_query(F.data.startswith("notify_"))
async def notify_settings_handler(callback: CallbackQuery):
    parts = callback.data.split("_")
    sub_id = int(parts[1])
    days = int(parts[2])
    await update_notify_days(sub_id, callback.message.chat.id, days)
    await callback.answer(f"Уведомление настроено за {days} д.")
    # Here ideally we should re-render the keyboard with the correct active button, 
    # but since it requires fetching the sub, let's just show an alert for simplicity in this MVP.
    # To do it properly:
    subs = await get_subscriptions(callback.message.chat.id)
    sub = next((s for s in subs if s['id'] == sub_id), None)
    if sub:
        await callback.message.edit_reply_markup(reply_markup=sub_action_keyboard(sub_id, sub['status'], days))
