import html as html_module
from aiogram import Router, F
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from database.db_manager import DatabaseManager

router = Router()

def esc(text):
    return html_module.escape(str(text)) if text else ""


@router.callback_query(F.data.startswith("cook_"))
async def cook_dish(callback: CallbackQuery):
    dish_id = int(callback.data.split("_")[1])
    dish = await DatabaseManager.get_dish_by_id(dish_id)
    if not dish:
        await callback.answer("⚠️ Блюдо не найдено")
        return

    user = await DatabaseManager.get_user(callback.from_user.id)
    if user and user.is_partner_linked:
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="❤️ Отправить партнеру", callback_data=f"suggest_dish_{dish_id}")],
            [InlineKeyboardButton(text="🔙 Назад", callback_data="main_menu")]
        ])
        await callback.message.edit_text(
            f"👨‍🍳 <b>Отличный выбор!</b>\n\n"
            f"Вы выбрали блюдо <b>{esc(dish.name)}</b>.\n\n"
            f"Хотите отправить это предложение партнеру?",
            reply_markup=keyboard
        )
    else:
        await callback.message.edit_text(
            f"👨‍🍳 <b>Приятного аппетита!</b>\n\n"
            f"Вы выбрали блюдо <b>{esc(dish.name)}</b>.\n\n"
            f"🔗 Привяжите партнера в профиле, чтобы отправлять ему предложения!",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="👤 Профиль", callback_data="profile")],
                [InlineKeyboardButton(text="🏠 Меню", callback_data="main_menu")]
            ])
        )
    await callback.answer()


@router.callback_query(F.data.startswith("fav_"))
async def toggle_favorite(callback: CallbackQuery):
    dish_id = int(callback.data.split("_")[1])
    favorites = await DatabaseManager.get_favorite_dishes(callback.from_user.id)
    is_favorite = any(f.id == dish_id for f in favorites)

    if is_favorite:
        await DatabaseManager.remove_favorite(callback.from_user.id, dish_id)
        await callback.answer("💔 Убрано из избранного")
    else:
        await DatabaseManager.add_favorite(callback.from_user.id, dish_id)
        await callback.answer("❤️ Добавлено в избранное!")

    dish = await DatabaseManager.get_dish_by_id(dish_id)
    if dish:
        favorites = await DatabaseManager.get_favorite_dishes(callback.from_user.id)
        is_favorite = any(f.id == dish.id for f in favorites)
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="👨‍🍳 Готовим!", callback_data=f"cook_{dish_id}")],
            [InlineKeyboardButton(
                text="❤️ В избранное" if not is_favorite else "💔 Убрать из избранного",
                callback_data=f"fav_{dish_id}"
            )],
            [InlineKeyboardButton(text="📖 Рецепт на Вики", callback_data=f"wiki_{dish_id}")],
            [InlineKeyboardButton(text="🏠 Меню", callback_data="main_menu")]
        ])
        await callback.message.edit_reply_markup(reply_markup=keyboard)


@router.callback_query(F.data.startswith("wiki_"))
async def show_wikipedia(callback: CallbackQuery):
    dish_id = int(callback.data.split("_")[1])
    dish = await DatabaseManager.get_dish_by_id(dish_id)
    if dish and dish.wikipedia_query:
        await callback.answer("🌐 Открываю Википедию...")
        await callback.message.answer(
            f"📖 <b>Полный рецепт на Википедии:</b>\n\n"
            f"https://ru.wikipedia.org/wiki/{dish.wikipedia_query.replace(' ', '_')}"
        )
    else:
        await callback.answer("⚠️ Нет ссылки на Википедию", show_alert=True)
