import html as html_module
from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from database.db_manager import DatabaseManager
from config import MAX_REPORT_LENGTH, ADMIN_ID

router = Router()


def esc(text):
    return html_module.escape(str(text)) if text else ""


class ReportState(StatesGroup):
    waiting_for_text = State()


@router.message(Command("report"))
async def start_report(message: Message, state: FSMContext):
    await state.clear()
    await state.set_state(ReportState.waiting_for_text)
    await message.answer(
        f"📝 <b>Отправка репорта</b>\n\n"
        f"Опишите проблему или предложение.\n"
        f"Максимальная длина: {MAX_REPORT_LENGTH} символов.\n\n"
        f"Отправьте текст сообщением:"
    )


@router.message(ReportState.waiting_for_text, F.text)
async def handle_report_text(message: Message, state: FSMContext):
    if len(message.text) > MAX_REPORT_LENGTH:
        await message.answer(f"❌ Текст слишком длинный! Максимум {MAX_REPORT_LENGTH} символов.")
        return
    report = await DatabaseManager.create_report(
        user_id=message.from_user.id,
        username=message.from_user.username,
        first_name=message.from_user.first_name,
        text=message.text
    )
    await state.clear()
    await message.answer("✅ <b>Репорт отправлен!</b> Спасибо за обратную связь.")
    try:
        await message.bot.send_message(
            chat_id=ADMIN_ID,
            text=f"📋 <b>Новый репорт #{report.id}</b>\n\n"
                 f"👤 От: {esc(message.from_user.first_name)} (@{esc(message.from_user.username) or 'anon'})\n"
                 f"📝 Текст: {esc(message.text[:400])}{'...' if len(message.text) > 400 else ''}\n"
                 f"🆔 User ID: {message.from_user.id}"
        )
    except Exception:
        pass
