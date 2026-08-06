import html as html_module
import random
import time
from aiogram import Router, F
from aiogram.filters import StateFilter
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from database.db_manager import DatabaseManager
from keyboards.main_keyboard import get_dish_actions_keyboard, get_catalog_pagination_keyboard
from services.wikipedia_service import WikipediaService
from config import DEFAULT_DISHES

router = Router()

user_pages = {}
PAGE_CACHE_TTL = 3600
MAX_CACHED_USERS = 5000


def esc(text):
    return html_module.escape(str(text)) if text else ""


def _cleanup_user_pages():
    now = time.time()
    expired = [uid for uid, data in user_pages.items() if now - data.get("ts", 0) > PAGE_CACHE_TTL]
    for uid in expired:
        del user_pages[uid]
    if len(user_pages) > MAX_CACHED_USERS:
        sorted_items = sorted(user_pages.items(), key=lambda x: x[1].get("ts", 0))
        for uid, _ in sorted_items[:len(sorted_items) // 2]:
            del user_pages[uid]


async def create_default_dishes():
    existing = await DatabaseManager.get_all_dishes()
    existing_names = {d.name for d in existing}
    for dish_data in DEFAULT_DISHES:
        if dish_data["name"] in existing_names:
            continue
        try:
            wiki_data = await WikipediaService.search_dish(dish_data["query"])
            await DatabaseManager.create_dish(
                name=dish_data["name"],
                description=wiki_data.get("description") if wiki_data else dish_data["description"],
                image_url=wiki_data.get("image_url") if wiki_data else None,
                cooking_time=dish_data["time"],
                source="wikipedia",
                wikipedia_query=dish_data["query"]
            )
        except Exception:
            pass


async def show_dish_page(message_or_callback, page: int, edit: bool = False):
    user_id = message_or_callback.from_user.id
    user_data = user_pages.get(user_id)
    if not user_data:
        if isinstance(message_or_callback, Message):
            await message_or_callback.answer("⚠️ Ошибка. Попробуйте снова.")
        return

    dishes = user_data["dishes"]
    total_pages = len(dishes)
    if page < 0 or page >= total_pages:
        return

    dish = dishes[page]

    image_url = dish.image_url
    if not image_url and dish.wikipedia_query:
        try:
            wiki_data = await WikipediaService.search_dish(dish.wikipedia_query)
            if wiki_data:
                image_url = wiki_data.get("image_url")
        except Exception:
            pass

    name = esc(dish.name)
    description = esc(dish.description) if dish.description else "Вкусное блюдо для романтического ужина."
    emoji = random.choice(["🍝", "🍕", "🥩", "🍣", "🥗", "🍲", "🌮", "🍜"])
    source = "🌟 Личный рецепт" if dish.source == "user" else "📚 Википедия"

    card_text = (
        f"{emoji} <b>{name}</b>\n\n"
        f"📜 {description}\n\n"
        f"⏱ Время приготовления: {dish.cooking_time} минут\n"
        f"📌 Источник: {source}\n\n"
        f"Страница {page + 1} из {total_pages}"
    )

    favorites = await DatabaseManager.get_favorite_dishes(user_id)
    is_favorite = any(f.id == dish.id for f in favorites)

    keyboard = get_dish_actions_keyboard(dish.id, is_favorite)
    pagination = get_catalog_pagination_keyboard(page, total_pages)
    keyboard.inline_keyboard.extend(pagination.inline_keyboard)

    if edit and isinstance(message_or_callback, CallbackQuery):
        msg = message_or_callback.message
        try:
            if msg.photo:
                await msg.edit_caption(caption=card_text, reply_markup=keyboard)
            else:
                await msg.edit_text(card_text, reply_markup=keyboard)
        except Exception:
            pass
    else:
        msg = message_or_callback
        if image_url:
            try:
                await msg.answer_photo(photo=image_url, caption=card_text, reply_markup=keyboard)
            except Exception:
                await msg.answer(card_text, reply_markup=keyboard)
        else:
            await msg.answer(card_text, reply_markup=keyboard)


@router.message(F.text == "🍽 Что приготовим сегодня?")
@router.message(StateFilter("*"), F.text == "🍽 Что приготовим сегодня?")
async def show_catalog(message: Message, state: FSMContext):
    await state.clear()
    dishes = await DatabaseManager.get_all_dishes()
    if not dishes:
        await create_default_dishes()
        dishes = await DatabaseManager.get_all_dishes()
    if not dishes:
        await message.answer("😅 Пока нет блюд в каталоге. Попробуйте добавить свое!")
        return

    _cleanup_user_pages()
    user_pages[message.from_user.id] = {"dishes": dishes, "page": 0, "ts": time.time()}
    await show_dish_page(message, 0)


@router.callback_query(F.data.startswith("catalog_page_"))
async def catalog_page_callback(callback: CallbackQuery):
    page = int(callback.data.split("_")[2])
    user_data = user_pages.get(callback.from_user.id)
    if user_data and 0 <= page < len(user_data["dishes"]):
        user_data["page"] = page
        user_data["ts"] = time.time()
        await show_dish_page(callback, page, edit=True)
    await callback.answer()


@router.callback_query(F.data == "random_dish")
async def random_dish_callback(callback: CallbackQuery):
    dishes = await DatabaseManager.get_all_dishes()
    if not dishes:
        await callback.answer("😅 Нет блюд!", show_alert=True)
        return
    dish = random.choice(dishes)
    _cleanup_user_pages()
    user_pages[callback.from_user.id] = {"dishes": dishes, "page": dishes.index(dish), "ts": time.time()}
    await show_dish_page(callback, dishes.index(dish), edit=True)
    await callback.answer("🎲 Случайный выбор!")


@router.message(F.text == "🎲 Случайный ужин")
@router.message(StateFilter("*"), F.text == "🎲 Случайный ужин")
async def random_dinner(message: Message, state: FSMContext):
    await state.clear()
    dishes = await DatabaseManager.get_all_dishes()
    if not dishes:
        await create_default_dishes()
        dishes = await DatabaseManager.get_all_dishes()
    if not dishes:
        await message.answer("😅 Нет блюд в базе!")
        return

    dish = random.choice(dishes)
    _cleanup_user_pages()
    user_pages[message.from_user.id] = {"dishes": dishes, "page": dishes.index(dish), "ts": time.time()}

    image_url = dish.image_url
    if not image_url and dish.wikipedia_query:
        try:
            wiki_data = await WikipediaService.search_dish(dish.wikipedia_query)
            if wiki_data:
                image_url = wiki_data.get("image_url")
        except Exception:
            pass

    name = esc(dish.name)
    description = esc(dish.description) if dish.description else "Вкусное блюдо для романтического ужина."
    emoji = random.choice(["🍝", "🍕", "🥩", "🍣", "🥗", "🍲", "🌮", "🍜"])

    card_text = (
        f"🎲 <b>Случайный выбор на сегодня:</b>\n\n"
        f"{emoji} <b>{name}</b>\n\n"
        f"📜 {description}\n\n"
        f"⏱ Время приготовления: {dish.cooking_time} минут"
    )

    favorites = await DatabaseManager.get_favorite_dishes(message.from_user.id)
    is_favorite = any(f.id == dish.id for f in favorites)
    keyboard = get_dish_actions_keyboard(dish.id, is_favorite)

    if image_url:
        try:
            await message.answer_photo(photo=image_url, caption=card_text, reply_markup=keyboard)
        except Exception:
            await message.answer(card_text, reply_markup=keyboard)
    else:
        await message.answer(card_text, reply_markup=keyboard)
