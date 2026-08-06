import html as html_module
import random
import string
import time
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.filters import StateFilter
from database.db_manager import DatabaseManager
from keyboards.main_keyboard import get_partner_link_keyboard, get_main_keyboard, get_profile_keyboard

router = Router()


def esc(text):
    return html_module.escape(str(text)) if text else ""


class PartnerLinkState(StatesGroup):
    waiting_for_code = State()


invitation_codes = {}
MAX_CODES = 1000
CODE_TTL = 300


def _cleanup_codes():
    now = time.time()
    expired = [c for c, (uid, ts) in invitation_codes.items() if now - ts > CODE_TTL]
    for c in expired:
        del invitation_codes[c]
    if len(invitation_codes) > MAX_CODES:
        oldest = sorted(invitation_codes.items(), key=lambda x: x[1][1])[:len(invitation_codes) // 2]
        for c, _ in oldest:
            del invitation_codes[c]


async def show_profile(message: Message):
    user = await DatabaseManager.get_user(message.from_user.id)
    if not user:
        await message.answer("⚠️ Ошибка! Нажмите /start")
        return
    user_dishes = await DatabaseManager.get_user_dishes(message.from_user.id)
    favorites = await DatabaseManager.get_favorite_dishes(message.from_user.id)
    all_dishes = await DatabaseManager.get_all_dishes()
    first_name = esc(user.first_name) if user.first_name else "Пользователь"
    username = esc(user.username) if user.username else "не указан"
    partner_username = esc(user.partner_username) if user.partner_username else "привязан"
    profile_text = (
        f"👤 <b>Профиль пользователя</b>\n\n"
        f"📛 Имя: {first_name}\n"
        f"🔹 Username: @{username}\n"
        f"🔗 Партнер: {'❤️ ' + partner_username if user.is_partner_linked else '❌ не привязан'}\n\n"
        f"📊 <b>Статистика:</b>\n"
        f"• Рецептов добавлено: {len(user_dishes)}\n"
        f"• В избранном: {len(favorites)}\n"
        f"• Блюд в базе: {len(all_dishes)}"
    )
    await message.answer(profile_text, reply_markup=get_profile_keyboard())


@router.callback_query(F.data == "profile")
async def show_profile_from_callback(callback: CallbackQuery):
    await callback.message.delete()
    await show_profile(callback.message)
    await callback.answer()


@router.callback_query(F.data == "link_partner")
async def link_partner_menu(callback: CallbackQuery):
    user = await DatabaseManager.get_user(callback.from_user.id)
    if user and user.is_partner_linked:
        partner_username = esc(user.partner_username) if user.partner_username else "пользователю"
        await callback.message.edit_text(
            f"🔗 Вы уже привязаны к партнеру: @{partner_username}\n\n"
            f"Хотите изменить партнера?",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🔄 Сбросить привязку", callback_data="unlink_partner")],
                [InlineKeyboardButton(text="🔙 Назад", callback_data="profile_back")]
            ])
        )
    else:
        await callback.message.edit_text(
            "🔗 <b>Привязка партнера</b>\n\n"
            "Чтобы отправлять блюда второй половинке, свяжите ваши аккаунты.\n\n"
            "Выберите способ:",
            reply_markup=get_partner_link_keyboard()
        )
    await callback.answer()


@router.callback_query(F.data == "invite_partner")
async def invite_partner(callback: CallbackQuery):
    _cleanup_codes()
    code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
    invitation_codes[code] = (callback.from_user.id, time.time())
    await callback.message.edit_text(
        f"📤 <b>Код приглашения:</b>\n\n"
        f"<code>{code}</code>\n\n"
        f"Отправьте этот код вашему партнеру.\n"
        f"Он должен нажать 'Ввести код партнера' и ввести этот код.\n\n"
        f"⏱ Код действителен 5 минут.",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔄 Обновить код", callback_data="invite_partner")],
            [InlineKeyboardButton(text="🔙 Назад", callback_data="link_partner")]
        ])
    )
    await callback.answer()


@router.callback_query(F.data == "enter_code")
async def enter_code_menu(callback: CallbackQuery, state: FSMContext):
    await state.set_state(PartnerLinkState.waiting_for_code)
    await callback.message.edit_text(
        "📥 <b>Введите код партнера:</b>\n\n"
        "Отправьте мне код, который вы получили от партнера.",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔙 Назад", callback_data="link_partner")]
        ])
    )
    await callback.answer()


@router.message(PartnerLinkState.waiting_for_code, F.text)
async def handle_code_input(message: Message, state: FSMContext):
    code = message.text.strip().upper()
    if code not in invitation_codes:
        await message.answer("⚠️ Неверный или устаревший код приглашения.")
        return
    partner_id, ts = invitation_codes[code]
    if time.time() - ts > CODE_TTL:
        del invitation_codes[code]
        await message.answer("⏱ Код истёк. Попросите партнера создать новый.")
        await state.clear()
        return
    if partner_id == message.from_user.id:
        await message.answer("❌ Нельзя привязать самого себя.")
        return
    partner_user = await DatabaseManager.get_user(partner_id)
    if not partner_user:
        await message.answer("⚠️ Партнер не найден в базе бота.")
        return
    await DatabaseManager.update_partner(
        user_id=message.from_user.id,
        partner_id=partner_id,
        partner_username=partner_user.username or partner_user.first_name
    )
    await DatabaseManager.update_partner(
        user_id=partner_id,
        partner_id=message.from_user.id,
        partner_username=message.from_user.username or message.from_user.first_name
    )
    del invitation_codes[code]
    await state.clear()
    await message.answer(
        "✅ <b>Партнер успешно привязан!</b> ❤️",
        reply_markup=get_main_keyboard()
    )
    try:
        await message.bot.send_message(
            chat_id=partner_id,
            text=f"✅ <b>{esc(message.from_user.first_name)} привязал вас как партнера!</b> ❤️",
            reply_markup=get_main_keyboard()
        )
    except Exception:
        pass


@router.callback_query(F.data == "unlink_partner")
async def unlink_partner(callback: CallbackQuery):
    user = await DatabaseManager.get_user(callback.from_user.id)
    if not user or not user.partner_id:
        await callback.answer("Нет привязанного партнера.")
        return
    partner_id = user.partner_id
    await DatabaseManager.unlink_partner(callback.from_user.id)
    if partner_id:
        await DatabaseManager.unlink_partner(partner_id)
        await callback.message.edit_text(
            "🔄 <b>Привязка партнера сброшена.</b>\n\n"
            "Вы можете привязать нового партнера в любое время.",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🔗 Привязать партнера", callback_data="link_partner")],
                [InlineKeyboardButton(text="🏠 Меню", callback_data="main_menu")]
            ])
        )
        try:
            await callback.bot.send_message(
                chat_id=partner_id,
                text="🔄 Ваш партнер отвязал вас. Привязка сброшена.",
                reply_markup=get_main_keyboard()
            )
        except Exception:
            pass
    await callback.answer()


@router.callback_query(F.data == "profile_back")
async def profile_back(callback: CallbackQuery):
    await callback.message.delete()
    await show_profile(callback.message)
    await callback.answer()
