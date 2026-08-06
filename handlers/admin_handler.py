import hashlib
import html as html_module
import secrets
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from database.db_manager import DatabaseManager
from config import ADMIN_ID, ADMIN_PASSWORD_HASH

router = Router()


def esc(text):
    return html_module.escape(str(text)) if text else ""


class AdminAuthState(StatesGroup):
    waiting_for_password = State()


def is_admin(user_id: int) -> bool:
    return user_id == ADMIN_ID


def get_admin_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📊 Статистика", callback_data="admin_stats")],
        [InlineKeyboardButton(text="👥 Пользователи", callback_data="admin_users")],
        [InlineKeyboardButton(text="🏠 Выход", callback_data="admin_logout")]
    ])


@router.message(Command("admin"))
async def admin_login(message: Message, state: FSMContext):
    await state.clear()
    await state.set_state(AdminAuthState.waiting_for_password)
    if is_admin(message.from_user.id):
        await message.answer("🔐 <b>Панель администратора</b>\n\nВведите пароль:")
    else:
        await message.answer("🔐 <b>Введите пароль администратора:</b>")


@router.message(AdminAuthState.waiting_for_password, F.text)
async def handle_admin_password(message: Message, state: FSMContext):
    input_hash = hashlib.sha256(message.text.encode()).hexdigest()
    if secrets.compare_digest(input_hash, ADMIN_PASSWORD_HASH):
        await state.update_data(authenticated=True)
        await message.answer("✅ <b>Доступ разрешен!</b>", reply_markup=get_admin_keyboard())
    else:
        await state.clear()
        await message.answer("❌ <b>Неверный пароль!</b>")


@router.callback_query(F.data == "admin_stats")
async def admin_stats(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    if not is_admin(callback.from_user.id) and not data.get("authenticated"):
        await callback.answer("⛔ Доступ запрещен!", show_alert=True)
        return
    user_count = await DatabaseManager.get_user_count()
    dish_count = await DatabaseManager.get_dish_count()
    suggestion_count = await DatabaseManager.get_suggestion_count()
    stats_text = (
        f"📊 <b>Статистика</b>\n\n"
        f"👥 Пользователей: {user_count}\n"
        f"🍽 Блюд: {dish_count}\n"
        f"📨 Предложений: {suggestion_count}"
    )
    await callback.message.edit_text(
        stats_text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔙 Назад", callback_data="admin_back")]
        ])
    )
    await callback.answer()


@router.callback_query(F.data == "admin_users")
async def admin_users(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    if not is_admin(callback.from_user.id) and not data.get("authenticated"):
        await callback.answer("⛔ Доступ запрещен!", show_alert=True)
        return
    users = await DatabaseManager.get_all_users(limit=50)
    text = f"👥 <b>Пользователи ({len(users)})</b>\n\n"
    for user in users:
        username = f"@{user.username}" if user.username else "нет username"
        partner = "❤️" if user.is_partner_linked else "❌"
        text += f"• {esc(user.first_name)} ({username}) {partner}\n"
    await callback.message.edit_text(
        text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔙 Назад", callback_data="admin_back")]
        ])
    )
    await callback.answer()


@router.callback_query(F.data == "admin_back")
async def admin_back(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    if not is_admin(callback.from_user.id) and not data.get("authenticated"):
        await callback.answer("⛔ Доступ запрещен!", show_alert=True)
        return
    await callback.message.edit_text(
        "🔐 <b>Панель администратора</b>",
        reply_markup=get_admin_keyboard()
    )
    await callback.answer()


@router.callback_query(F.data == "admin_logout")
async def admin_logout(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text(
        "👋 Вы вышли из админ-панели.",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🏠 Главное меню", callback_data="main_menu")]
        ])
    )
    await callback.answer()
