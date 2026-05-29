from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from database import update_subscription_field, get_subscription
from datetime import datetime

router = Router()

class EditSub(StatesGroup):
    waiting_for_value = State()

def edit_fields_keyboard(sub_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Название", callback_data=f"editfield_{sub_id}_name"),
         InlineKeyboardButton(text="Стоимость", callback_data=f"editfield_{sub_id}_cost")],
        [InlineKeyboardButton(text="Периодичность", callback_data=f"editfield_{sub_id}_period"),
         InlineKeyboardButton(text="Дата списания", callback_data=f"editfield_{sub_id}_start_date")],
        [InlineKeyboardButton(text="Теги", callback_data=f"editfield_{sub_id}_tags"),
         InlineKeyboardButton(text="Карта", callback_data=f"editfield_{sub_id}_card_note")],
        [InlineKeyboardButton(text="🔙 Закрыть", callback_data="close_edit")]
    ])

@router.callback_query(F.data.startswith("edit_sub_"))
async def show_edit_menu(callback: CallbackQuery):
    sub_id = int(callback.data.split("_")[2])
    sub = await get_subscription(sub_id, callback.message.chat.id)
    if not sub:
        await callback.answer("Подписка не найдена.")
        return
    await callback.message.edit_text(
        f"🛠 Редактирование подписки **{sub['name']}**.\nВыберите, что хотите изменить:",
        parse_mode="Markdown",
        reply_markup=edit_fields_keyboard(sub_id)
    )

@router.callback_query(F.data == "close_edit")
async def close_edit(callback: CallbackQuery):
    await callback.message.delete()
    await callback.message.answer("Редактирование завершено. Нажмите '📋 Мои подписки', чтобы обновить список.")

@router.callback_query(F.data.startswith("editfield_"))
async def prompt_edit_value(callback: CallbackQuery, state: FSMContext):
    parts = callback.data.split("_")
    sub_id = int(parts[1])
    field = "_".join(parts[2:])
    
    await state.update_data(edit_sub_id=sub_id, edit_field=field)
    await state.set_state(EditSub.waiting_for_value)
    
    prompts = {
        'name': "Введите новое название:",
        'cost': "Введите новую стоимость (число):",
        'start_date': "Введите новую дату следующего списания (ДД.ММ.ГГГГ):",
        'tags': "Введите новые теги (или отправьте '-', чтобы удалить):",
        'card_note': "Введите новую заметку о карте (или отправьте '-', чтобы удалить):"
    }
    
    if field == 'period':
        markup = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📅 Месяц", callback_data="setperiod_month")],
            [InlineKeyboardButton(text="📆 Год", callback_data="setperiod_year")],
            [InlineKeyboardButton(text="🗓 Неделя", callback_data="setperiod_week")]
        ])
        await callback.message.edit_text("Выберите новую периодичность:", reply_markup=markup)
    else:
        markup = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="❌ Отмена", callback_data=f"edit_sub_{sub_id}")]])
        await callback.message.edit_text(prompts.get(field, "Введите новое значение:"), reply_markup=markup)
    await callback.answer()

@router.callback_query(EditSub.waiting_for_value, F.data.startswith("setperiod_"))
async def save_period(callback: CallbackQuery, state: FSMContext):
    period = callback.data.split("_")[1]
    data = await state.get_data()
    sub_id = data['edit_sub_id']
    
    await update_subscription_field(sub_id, callback.message.chat.id, 'period', period)
    await state.clear()
    
    await callback.message.edit_text("✅ Периодичность обновлена!", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔙 К редактированию", callback_data=f"edit_sub_{sub_id}")]]))

@router.message(EditSub.waiting_for_value)
async def save_edit_value(message: Message, state: FSMContext):
    data = await state.get_data()
    sub_id = data['edit_sub_id']
    field = data['edit_field']
    value = message.text
    
    if field == 'cost':
        try:
            value = float(value.replace(',', '.'))
            if value < 0: raise ValueError
        except ValueError:
            await message.answer("Пожалуйста, введите корректное число.")
            return
    elif field == 'start_date':
        try:
            value = datetime.strptime(value.replace('-', '.'), "%d.%m.%Y").date().isoformat()
        except ValueError:
            await message.answer("Неверный формат. Используйте ДД.ММ.ГГГГ.")
            return
    elif field in ['tags', 'card_note']:
        if value == '-':
            value = ""
            
    await update_subscription_field(sub_id, message.chat.id, field, value)
    await state.clear()
    await message.answer("✅ Значение успешно обновлено!", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔙 К меню редактирования", callback_data=f"edit_sub_{sub_id}")]]))
