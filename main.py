import asyncio
from aiogram import Bot, Dispatcher, Router
from aiogram.types import BotCommand, CallbackQuery
from aiogram import F
from config import BOT_TOKEN
from database.db_manager import init_db
from handlers import (
    start_router,
    catalog_router,
    suggestion_router,
    user_dishes_router,
    cook_router,
    profile_router,
    report_router,
    admin_router,
)
from keyboards.main_keyboard import get_main_keyboard
from logging_config import logger

router = Router()


@router.callback_query(F.data == "main_menu")
async def main_menu_callback(callback: CallbackQuery):
    await callback.message.answer("🏠 Главное меню:", reply_markup=get_main_keyboard())
    await callback.answer()


async def set_commands(bot: Bot):
    commands = [
        BotCommand(command="start", description="🏠 Главное меню"),
        BotCommand(command="help", description="ℹ️ Помощь"),
        BotCommand(command="menu", description="🍽 Открыть меню"),
        BotCommand(command="report", description="📝 Написать репорт"),
    ]
    await bot.set_my_commands(commands)


async def main():
    await init_db()
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()
    await set_commands(bot)

    dp.include_router(start_router)
    dp.include_router(catalog_router)
    dp.include_router(suggestion_router)
    dp.include_router(user_dishes_router)
    dp.include_router(cook_router)
    dp.include_router(profile_router)
    dp.include_router(report_router)
    dp.include_router(admin_router)
    dp.include_router(router)

    logger.info("🚀 Бот запущен!")
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
