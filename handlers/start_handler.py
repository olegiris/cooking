import html as html_module
from aiogram import Router, F
from aiogram.filters import Command, StateFilter
from aiogram.types import Message
from aiogram.fsm.context import FSMContext
from database.db_manager import DatabaseManager
from keyboards.main_keyboard import get_main_keyboard

router = Router()

def esc(text):
    return html_module.escape(str(text)) if text else ""


@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    user = await DatabaseManager.get_user(message.from_user.id)
    if not user:
        user = await DatabaseManager.create_user(
            user_id=message.from_user.id,
            first_name=message.from_user.first_name,
            username=message.from_user.username,
            last_name=message.from_user.last_name
        )
        welcome = (
            f"🍽 <b>Добро пожаловать в EatTogether!</b>\n\n"
            f"✨ Бот для романтических и вкусных ужинов вдвоем.\n\n"
            f"📌 <b>Что я умею:</b>\n"
            f"• Показывать красивые блюда с картинками из Википедии\n"
            f"• Отправлять выбор блюда второй половинке ❤️\n"
            f"• Хранить ваши любимые рецепты\n"
            f"• Давать случайные идеи для ужина\n"
            f"• Позволять загружать свои собственные рецепты\n\n"
            f"👇 <b>Начните с главного меню</b>"
        )
        await message.answer(welcome, reply_markup=get_main_keyboard())
    else:
        await message.answer(f"👋 С возвращением, {esc(user.first_name)}!", reply_markup=get_main_keyboard())


@router.message(Command("help"))
async def cmd_help(message: Message, state: FSMContext):
    await state.clear()
    help_text = (
        "ℹ️ <b>Помощь по боту EatTogether</b>\n\n"
        "🍽 <b>Что приготовим сегодня?</b> — просмотр каталога блюд\n"
        "❤️ <b>Отправить выбор партнеру</b> — отправить блюдо партнеру\n"
        "📚 <b>Мои рецепты</b> — ваши личные рецепты\n"
        "➕ <b>Добавить свое блюдо</b> — создать новый рецепт\n"
        "🎲 <b>Случайный ужин</b> — случайное блюдо\n"
        "👤 <b>Профиль</b> — настройки и привязка партнера\n\n"
        "💡 Сначала привяжите партнера в профиле!"
    )
    await message.answer(help_text)


@router.message(Command("menu"))
async def cmd_menu(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("🏠 Главное меню:", reply_markup=get_main_keyboard())


@router.message(F.text == "👤 Профиль")
@router.message(StateFilter("*"), F.text == "👤 Профиль")
async def show_profile_from_text(message: Message, state: FSMContext):
    await state.clear()
    from handlers.profile_handler import show_profile
    await show_profile(message)
