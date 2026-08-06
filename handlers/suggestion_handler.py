import html as html_module
from aiogram import Router, F
from aiogram.filters import StateFilter
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from database.db_manager import DatabaseManager
from keyboards.main_keyboard import get_suggestion_keyboard, get_main_keyboard
from services.wikipedia_service import WikipediaService

router = Router()

def esc(text):
    return html_module.escape(str(text)) if text else ""


@router.message(F.text == "❤️ Отправить выбор партнеру")
@router.message(StateFilter("*"), F.text == "❤️ Отправить выбор партнеру")
async def send_to_partner_menu(message: Message, state: FSMContext):
    await state.clear()
    user = await DatabaseManager.get_user(message.from_user.id)
    if not user or not user.is_partner_linked:
        await message.answer(
            "⚠️ <b>Сначала привяжите партнера!</b>\n\n"
            "Перейдите в 👤 Профиль и нажмите 'Привязать партнера'"
        )
        return

    favorites = await DatabaseManager.get_favorite_dishes(message.from_user.id)
    if not favorites:
        await message.answer(
            "📭 У вас пока нет избранных блюд.\n\n"
            "Добавьте блюда в избранное ❤️ или выберите из каталога 🍽",
            reply_markup=get_main_keyboard()
        )
        return

    buttons = []
    for dish in favorites[:10]:
        buttons.append([InlineKeyboardButton(text=f"🍽 {dish.name}", callback_data=f"suggest_dish_{dish.id}")])
    buttons.append([InlineKeyboardButton(text="🏠 Назад", callback_data="main_menu")])

    await message.answer(
        "❤️ <b>Выберите блюдо для отправки партнеру:</b>\n\n"
        "Показаны ваши избранные блюда",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
    )


@router.callback_query(F.data.startswith("suggest_dish_"))
async def suggest_dish_callback(callback: CallbackQuery):
    dish_id = int(callback.data.split("_")[2])
    user = await DatabaseManager.get_user(callback.from_user.id)
    dish = await DatabaseManager.get_dish_by_id(dish_id)

    if not user or not user.is_partner_linked:
        await callback.answer("⚠️ Партнер не привязан!", show_alert=True)
        return
    if not dish:
        await callback.answer("⚠️ Блюдо не найдено!", show_alert=True)
        return

    suggestion = await DatabaseManager.create_suggestion(
        from_user_id=callback.from_user.id,
        to_user_id=user.partner_id,
        dish_id=dish_id
    )

    image_url = dish.image_url
    if not image_url and dish.wikipedia_query:
        try:
            wiki_data = await WikipediaService.search_dish(dish.wikipedia_query)
            if wiki_data:
                image_url = wiki_data.get("image_url")
        except Exception:
            pass

    partner_name = esc(user.first_name) if user.first_name else "Партнер"
    dish_name = esc(dish.name)
    dish_description = esc(dish.description) if dish.description else "Вкусное блюдо для романтического ужина."

    partner_text = (
        f"❤️ <b>Твой партнер ({partner_name}) хочет удивить тебя!</b>\n\n"
        f"📨 <b>Предложение дня:</b>\n"
        f"🍽 <b>{dish_name}</b>\n\n"
        f"📜 {dish_description}\n\n"
        f"⏱ Время приготовления: {dish.cooking_time} минут\n\n"
        f"✨ <b>Что делаем?</b>"
    )

    keyboard = get_suggestion_keyboard(suggestion.id)

    try:
        if image_url:
            await callback.bot.send_photo(
                chat_id=user.partner_id, photo=image_url, caption=partner_text, reply_markup=keyboard
            )
        else:
            await callback.bot.send_message(chat_id=user.partner_id, text=partner_text, reply_markup=keyboard)

        await callback.message.edit_text(
            f"✅ Блюдо <b>{dish_name}</b> успешно отправлено {esc(user.partner_username) or 'партнеру'}! ❤️",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🏠 Назад", callback_data="main_menu")]
            ])
        )
        await callback.answer("🎉 Отправлено!")
    except Exception:
        await callback.answer("⚠️ Партнер еще не запустил бота!", show_alert=True)


@router.callback_query(F.data.startswith("accept_"))
async def accept_suggestion(callback: CallbackQuery):
    suggestion_id = int(callback.data.split("_")[1])
    suggestion = await DatabaseManager.get_suggestion_by_id(suggestion_id)
    if not suggestion:
        await callback.answer("⚠️ Предложение не найдено!", show_alert=True)
        return
    if suggestion.to_user_id != callback.from_user.id:
        await callback.answer("⛔ Это предложение не вам!", show_alert=True)
        return

    await DatabaseManager.update_suggestion_status(suggestion_id, "accepted")
    dish = await DatabaseManager.get_dish_by_id(suggestion.dish_id)
    dish_name = esc(dish.name) if dish else "блюдо"

    await callback.message.edit_text(
        f"✅ <b>Отлично!</b> Вы приняли предложение.\n\n"
        f"🍽 Сегодня готовим <b>{dish_name}</b>!\n\n"
        f"👨‍🍳 Приятного аппетита! 🍷",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🏠 Меню", callback_data="main_menu")]
        ])
    )
    try:
        await callback.bot.send_message(
            chat_id=suggestion.from_user_id,
            text=f"🎉 Ваш партнер принял предложение!\n\n🍽 Готовим <b>{dish_name}</b>!"
        )
    except Exception:
        pass
    await callback.answer("🎉 Принято!")


@router.callback_query(F.data.startswith("reject_"))
async def reject_suggestion(callback: CallbackQuery):
    suggestion_id = int(callback.data.split("_")[1])
    suggestion = await DatabaseManager.get_suggestion_by_id(suggestion_id)
    if not suggestion:
        await callback.answer("⚠️ Предложение не найдено!", show_alert=True)
        return
    if suggestion.to_user_id != callback.from_user.id:
        await callback.answer("⛔ Это предложение не вам!", show_alert=True)
        return

    await DatabaseManager.update_suggestion_status(suggestion_id, "rejected")
    await callback.message.edit_text(
        "❌ Вы отклонили предложение.\n\n"
        "💡 Выберите другое блюдо в каталоге и отправьте партнеру.",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🍽 Каталог", callback_data="catalog")],
            [InlineKeyboardButton(text="🏠 Меню", callback_data="main_menu")]
        ])
    )
    try:
        await callback.bot.send_message(
            chat_id=suggestion.from_user_id,
            text="😔 Партнер отклонил предложение. Попробуйте выбрать другое блюдо!"
        )
    except Exception:
        pass
    await callback.answer("❌ Отклонено")


@router.callback_query(F.data == "catalog")
async def go_to_catalog(callback: CallbackQuery):
    await callback.message.delete()
    await callback.message.answer("🍽 Выберите блюдо из каталога:", reply_markup=get_main_keyboard())
    await callback.answer()
