from aiogram import Router, F
from aiogram.filters import StateFilter
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State, any_state
from datetime import datetime, date
from dateutil.relativedelta import relativedelta
from database import add_subscription
from handlers.common import get_main_keyboard

router = Router()

class AddSub(StatesGroup):
    name = State()
    cost = State()
    period = State()
    original_start_date = State()
    start_date = State()
    tags = State()
    card_note = State()

def skip_keyboard(callback_data: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➡️ Пропустить", callback_data=callback_data)]
    ])

def period_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📅 Месяц", callback_data="period_month")],
        [InlineKeyboardButton(text="📆 Год", callback_data="period_year")],
        [InlineKeyboardButton(text="🗓 Неделя", callback_data="period_week")]
    ])

@router.message(F.text == "➕ Добавить подписку", StateFilter(any_state))
async def start_add_sub(message: Message, state: FSMContext):
    await state.set_state(AddSub.name)
    await message.answer("Введите название подписки (например, Netflix):", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_add")]]))

@router.callback_query(F.data == "cancel_add")
async def cancel_add(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("❌ Добавление подписки отменено.")
    await callback.answer()

@router.message(AddSub.name)
async def process_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await state.set_state(AddSub.cost)
    await message.answer("Введите стоимость подписки в рублях (например, 299 или 399.50):")

@router.message(AddSub.cost)
async def process_cost(message: Message, state: FSMContext):
    try:
        cost = float(message.text.replace(',', '.'))
        if cost < 0:
            raise ValueError
        await state.update_data(cost=cost)
        await state.set_state(AddSub.period)
        await message.answer("Выберите периодичность списаний:", reply_markup=period_keyboard())
    except ValueError:
        await message.answer("Пожалуйста, введите корректное число (например, 299).")

@router.callback_query(AddSub.period, F.data.startswith("period_"))
async def process_period(callback: CallbackQuery, state: FSMContext):
    period = callback.data.split("_")[1]
    await state.update_data(period=period)
    
    period_names = {"month": "Месяц", "year": "Год", "week": "Неделя"}
    await callback.message.edit_text(f"Периодичность: {period_names[period]}")
    
    await state.set_state(AddSub.original_start_date)
    await callback.message.answer(
        "Введите **дату оформления подписки (первого списания)** в формате ДД.ММ.ГГГГ (например, 15.01.2023), чтобы бот сам рассчитал следующее списание.\n\nИли нажмите Пропустить, чтобы сразу указать дату следующего списания:",
        parse_mode="Markdown",
        reply_markup=skip_keyboard("skip_original_date")
    )
    await callback.answer()

@router.callback_query(AddSub.original_start_date, F.data == "skip_original_date")
async def skip_original_date(callback: CallbackQuery, state: FSMContext):
    await state.set_state(AddSub.start_date)
    await callback.message.edit_text("Вы пропустили ввод даты оформления.")
    await callback.message.answer(
        "Тогда введите **дату следующего списания** в формате ДД.ММ.ГГГГ (например, 30.05.2024):",
        parse_mode="Markdown"
    )
    await callback.answer()

@router.message(AddSub.original_start_date)
async def process_original_start_date(message: Message, state: FSMContext):
    try:
        date_str = message.text.replace('-', '.')
        orig_date = datetime.strptime(date_str, "%d.%m.%Y").date()
        
        data = await state.get_data()
        period = data['period']
        
        # Вычисляем следующее списание
        today = date.today()
        next_date = orig_date
        
        if period == 'month':
            delta = relativedelta(months=1)
        elif period == 'year':
            delta = relativedelta(years=1)
        elif period == 'week':
            delta = relativedelta(weeks=1)
            
        while next_date <= today:
            next_date += delta
            
        await state.update_data(start_date=next_date.isoformat())
        
        await state.set_state(AddSub.tags)
        await message.answer(
            f"Отлично! Бот рассчитал следующее списание: **{next_date.strftime('%d.%m.%Y')}**.\n\nМожете отправить тег или эмодзи для этой подписки (например, 🍿) или пропустить этот шаг:",
            parse_mode="Markdown",
            reply_markup=skip_keyboard("skip_tags")
        )
    except ValueError:
        await message.answer("Неверный формат даты. Пожалуйста, используйте формат ДД.ММ.ГГГГ (например, 15.01.2023).")

@router.message(AddSub.period)
async def process_period_invalid(message: Message):
    await message.answer("Пожалуйста, используйте кнопки для выбора периода.", reply_markup=period_keyboard())

@router.message(AddSub.start_date)
async def process_start_date(message: Message, state: FSMContext):
    try:
        date_str = message.text.replace('-', '.')
        date_obj = datetime.strptime(date_str, "%d.%m.%Y").date()
        await state.update_data(start_date=date_obj.isoformat())
        await state.set_state(AddSub.tags)
        await message.answer("Отлично! Можете отправить тег или эмодзи для этой подписки (например, 🍿) или пропустить этот шаг:", reply_markup=skip_keyboard("skip_tags"))
    except ValueError:
        await message.answer("Неверный формат даты. Пожалуйста, используйте формат ДД.ММ.ГГГГ (например, 30.05.2024).")

@router.callback_query(AddSub.tags, F.data == "skip_tags")
async def skip_tags(callback: CallbackQuery, state: FSMContext):
    await state.update_data(tags="")
    await callback.message.edit_text("Теги пропущены.")
    await ask_card_note(callback.message, state)
    await callback.answer()

@router.message(AddSub.tags)
async def process_tags(message: Message, state: FSMContext):
    await state.update_data(tags=message.text)
    await ask_card_note(message, state)

async def ask_card_note(message: Message, state: FSMContext):
    await state.set_state(AddSub.card_note)
    await message.answer("И последнее: можете добавить заметку, с какой карты списываются деньги, или пропустить:", reply_markup=skip_keyboard("skip_card_note"))

@router.callback_query(AddSub.card_note, F.data == "skip_card_note")
async def skip_card_note(callback: CallbackQuery, state: FSMContext):
    await state.update_data(card_note="")
    await callback.message.edit_text("Заметка пропущена.")
    await save_subscription(callback.message, state)
    await callback.answer()

@router.message(AddSub.card_note)
async def process_card_note(message: Message, state: FSMContext):
    await state.update_data(card_note=message.text)
    await save_subscription(message, state)

async def save_subscription(message: Message, state: FSMContext):
    data = await state.get_data()
    await add_subscription(
        user_id=message.chat.id,
        name=data['name'],
        cost=data['cost'],
        start_date=data['start_date'],
        period=data['period'],
        tags=data['tags'],
        card_note=data['card_note']
    )
    await state.clear()
    
    msg_text = f"✅ Подписка **{data['name']}** успешно добавлена!\n"
    msg_text += f"Стоимость: {data['cost']} ₽\n"
    await message.answer(msg_text, parse_mode="Markdown", reply_markup=get_main_keyboard())
