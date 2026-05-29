from aiogram import Router, F
from aiogram.filters import CommandStart, StateFilter
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from aiogram.fsm.state import any_state
from aiogram.fsm.context import FSMContext

router = Router()

def get_main_keyboard():
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="➕ Добавить подписку")],
            [KeyboardButton(text="📋 Мои подписки")]
        ],
        resize_keyboard=True
    )
    return keyboard

@router.message(CommandStart(), StateFilter(any_state))
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "Привет! Я бот для отслеживания подписок. 📊\n"
        "С моей помощью ты больше не забудешь о предстоящих списаниях с карты.\n\n"
        "Выбери действие в меню ниже:",
        reply_markup=get_main_keyboard()
    )
