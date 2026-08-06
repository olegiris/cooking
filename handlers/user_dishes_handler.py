import html as html_module
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.filters import StateFilter
from database.db_manager import DatabaseManager
from keyboards.main_keyboard import get_main_keyboard

router = Router()


def esc(text):
    return html_module.escape(str(text)) if text else ""


class AddDishState(StatesGroup):
    waiting_for_photo = State()
    waiting_for_name = State()
    waiting_for_description = State()
    waiting_for_time = State()
    waiting_for_confirm = State()


@router.message(F.text == "➕ Добавить свое блюдо")
@router.message(StateFilter("*"), F.text == "➕ Добавить свое блюдо")
async def add_user_dish(message: Message, state: FSMContext):
    await state.clear()
    await state.set_state(AddDishState.waiting_for_photo)
    await message.answer(
        "📸 <b>Добавление своего рецепта!</b>\n\n"
        "Шаг 1 из 5: Отправьте фото блюда\n"
        "(можно пропустить)",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="⏭️ Пропустить фото", callback_data="skip_photo")]
        ])
    )


@router.callback_query(F.data == "skip_photo")
async def skip_photo(callback: CallbackQuery, state: FSMContext):
    await state.update_data(has_photo=False)
    await state.set_state(AddDishState.waiting_for_name)
    await callback.message.edit_text("📝 Шаг 2 из 5: Введите название блюда:")
    await callback.answer()


@router.message(AddDishState.waiting_for_photo, F.photo)
async def process_photo(message: Message, state: FSMContext):
    photo = message.photo[-1]
    await state.update_data(photo_file_id=photo.file_id, has_photo=True)
    await state.set_state(AddDishState.waiting_for_name)
    await message.answer("📝 Шаг 2 из 5: Введите название блюда:")


@router.message(AddDishState.waiting_for_name, F.text)
async def process_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await state.set_state(AddDishState.waiting_for_description)
    await message.answer("📝 Шаг 3 из 5: Введите описание и ингредиенты блюда:")


@router.message(AddDishState.waiting_for_description, F.text)
async def process_description(message: Message, state: FSMContext):
    await state.update_data(description=message.text)
    await state.set_state(AddDishState.waiting_for_time)
    await message.answer("⏱ Шаг 4 из 5: Введите время приготовления (в минутах):\nНапример: 30")


@router.message(AddDishState.waiting_for_time, F.text)
async def process_time(message: Message, state: FSMContext):
    try:
        time_val = int(message.text)
        if time_val < 1 or time_val > 600:
            await message.answer("⏱ Введите время от 1 до 600 минут:")
            return
        await state.update_data(cooking_time=time_val)
        data = await state.get_data()
        preview = (
            f"📋 <b>Ваше блюдо:</b>\n\n"
            f"🍽 Название: {esc(data['name'])}\n"
            f"📜 Описание: {esc(data['description'])}\n"
            f"⏱ Время: {data['cooking_time']} минут\n"
            f"🖼 Фото: {'✅ Есть' if data.get('has_photo') else '❌ Нет'}\n\n"
            f"Сохранить блюдо?"
        )
        await state.set_state(AddDishState.waiting_for_confirm)
        await message.answer(
            preview,
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="✅ Сохранить", callback_data="save_dish")],
                [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_dish")]
            ])
        )
    except ValueError:
        await message.answer("⏱ Введите число (в минутах):")


@router.callback_query(F.data == "save_dish")
async def save_user_dish(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    dish = await DatabaseManager.create_dish(
        name=data['name'],
        description=data['description'],
        image_url=None,
        cooking_time=data['cooking_time'],
        created_by=callback.from_user.id,
        source="user"
    )
    if data.get('has_photo') and data.get('photo_file_id'):
        await DatabaseManager.update_dish_image_file_id(dish.id, data['photo_file_id'])
    await state.clear()
    await callback.message.edit_text(
        f"✅ <b>Блюдо '{esc(data['name'])}' успешно добавлено!</b> 🌟\n\n"
        f"Оно доступно в разделе '📚 Мои рецепты'",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🏠 Меню", callback_data="main_menu")]
        ])
    )
    await callback.answer("🎉 Блюдо сохранено!")


@router.callback_query(F.data == "cancel_dish")
async def cancel_add_dish(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text(
        "❌ Добавление блюда отменено.",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🏠 Меню", callback_data="main_menu")]
        ])
    )
    await callback.answer()


@router.message(F.text == "📚 Мои рецепты")
@router.message(StateFilter("*"), F.text == "📚 Мои рецепты")
async def show_my_recipes(message: Message, state: FSMContext):
    await state.clear()
    user_dishes = await DatabaseManager.get_user_dishes(message.from_user.id)
    if not user_dishes:
        await message.answer(
            "📭 У вас пока нет своих рецептов.\n\n"
            "➕ Нажмите 'Добавить свое блюдо', чтобы создать первый рецепт!",
            reply_markup=get_main_keyboard()
        )
        return
    buttons = []
    for dish in user_dishes[:10]:
        buttons.append([InlineKeyboardButton(
            text=f"🍽 {dish.name} ({dish.cooking_time} мин)",
            callback_data=f"my_dish_{dish.id}"
        )])
    buttons.append([InlineKeyboardButton(text="🏠 Назад", callback_data="main_menu")])
    await message.answer(
        f"📚 <b>Ваши рецепты ({len(user_dishes)})</b>\n\n"
        f"Выберите блюдо для просмотра:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
    )


@router.callback_query(F.data.startswith("my_dish_"))
async def show_my_dish(callback: CallbackQuery):
    dish_id = int(callback.data.split("_")[2])
    dish = await DatabaseManager.get_dish_by_id(dish_id)
    if not dish:
        await callback.answer("⚠️ Блюдо не найдено")
        return
    card_text = (
        f"🌟 <b>{esc(dish.name)}</b>\n\n"
        f"📜 {esc(dish.description) or 'Вкусное домашнее блюдо.'}\n\n"
        f"⏱ Время приготовления: {dish.cooking_time} минут\n"
        f"👤 Добавлено вами"
    )
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👨‍🍳 Готовим!", callback_data=f"cook_{dish.id}")],
        [InlineKeyboardButton(text="🗑 Удалить рецепт", callback_data=f"delete_dish_{dish.id}")],
        [InlineKeyboardButton(text="🔙 Назад", callback_data="my_recipes_back")]
    ])
    if dish.image_file_id:
        await callback.message.answer_photo(photo=dish.image_file_id, caption=card_text, reply_markup=keyboard)
    else:
        await callback.message.answer(card_text, reply_markup=keyboard)
    await callback.answer()


@router.callback_query(F.data == "my_recipes_back")
async def back_to_my_recipes(callback: CallbackQuery):
    await callback.message.delete()
    await show_my_recipes(callback.message)
    await callback.answer()


@router.callback_query(F.data.startswith("delete_dish_"))
async def delete_user_dish(callback: CallbackQuery):
    dish_id = int(callback.data.split("_")[2])
    dish = await DatabaseManager.get_dish_by_id(dish_id)
    if not dish or dish.created_by != callback.from_user.id:
        await callback.answer("⚠️ Вы не можете удалить это блюдо!", show_alert=True)
        return
    await DatabaseManager.delete_dish(dish_id)
    await callback.message.edit_text(
        f"🗑 Блюдо <b>{esc(dish.name)}</b> удалено.",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📚 Мои рецепты", callback_data="my_recipes_back")],
            [InlineKeyboardButton(text="🏠 Меню", callback_data="main_menu")]
        ])
    )
    await callback.answer("🗑 Удалено!")
