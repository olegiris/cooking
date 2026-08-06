from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton


def get_main_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🍽 Что приготовим сегодня?"), KeyboardButton(text="❤️ Отправить выбор партнеру")],
            [KeyboardButton(text="📚 Мои рецепты"), KeyboardButton(text="➕ Добавить свое блюдо")],
            [KeyboardButton(text="🎲 Случайный ужин"), KeyboardButton(text="👤 Профиль")],
        ],
        resize_keyboard=True,
        one_time_keyboard=False
    )


def get_dish_actions_keyboard(dish_id: int, is_favorite: bool = False) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👨‍🍳 Готовим!", callback_data=f"cook_{dish_id}")],
        [InlineKeyboardButton(
            text="❤️ В избранное" if not is_favorite else "💔 Убрать из избранного",
            callback_data=f"fav_{dish_id}"
        )],
        [InlineKeyboardButton(text="📖 Рецепт на Вики", callback_data=f"wiki_{dish_id}"),
         InlineKeyboardButton(text="🔄 Случайное", callback_data="random_dish")]
    ])


def get_catalog_pagination_keyboard(page: int, total_pages: int) -> InlineKeyboardMarkup:
    buttons = []
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton(text="⬅️ Назад", callback_data=f"catalog_page_{page-1}"))
    if page < total_pages - 1:
        nav.append(InlineKeyboardButton(text="Вперед ➡️", callback_data=f"catalog_page_{page+1}"))
    if nav:
        buttons.append(nav)
    buttons.append([InlineKeyboardButton(text="🏠 В главное меню", callback_data="main_menu")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_suggestion_keyboard(suggestion_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Принять и готовить!", callback_data=f"accept_{suggestion_id}")],
        [InlineKeyboardButton(text="❌ Предложить другое", callback_data=f"reject_{suggestion_id}")]
    ])


def get_profile_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔗 Привязать партнера", callback_data="link_partner")],
        [InlineKeyboardButton(text="🏠 Главное меню", callback_data="main_menu")]
    ])


def get_partner_link_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📤 Создать код приглашения", callback_data="invite_partner")],
        [InlineKeyboardButton(text="📥 Ввести код партнера", callback_data="enter_code")],
        [InlineKeyboardButton(text="🔙 Назад", callback_data="profile_back")]
    ])


def get_confirm_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Да", callback_data="confirm_yes"),
         InlineKeyboardButton(text="❌ Нет", callback_data="confirm_no")]
    ])
