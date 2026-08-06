import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN не найден! Создайте файл .env и добавьте BOT_TOKEN=ваш_токен")

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///eat_together.db")

PROXY_URL = os.getenv("PROXY_URL", None)
PROXY_TYPE = os.getenv("PROXY_TYPE", "socks5")

WIKIPEDIA_API_URL = "https://ru.wikipedia.org/w/api.php"
USER_AGENT = "EatTogetherBot/1.0 (https://t.me/EatTogetherBot)"

CONNECTION_TIMEOUT = 30
READ_TIMEOUT = 60

ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
ADMIN_PASSWORD_HASH = os.getenv("ADMIN_PASSWORD_HASH", "")

RATE_LIMIT_REQUESTS = int(os.getenv("RATE_LIMIT_REQUESTS", "30"))
RATE_LIMIT_WINDOW = int(os.getenv("RATE_LIMIT_WINDOW", "60"))

MAX_REPORT_LENGTH = int(os.getenv("MAX_REPORT_LENGTH", "1000"))

DEFAULT_DISHES = [
    {"name": "Паста Карбонара", "query": "Карбонара",
     "description": "Классическая итальянская паста с яйцом, сыром Пеккорино, гуанчиале и черным перцем.", "time": 25},
    {"name": "Пицца Маргарита", "query": "Пицца_Маргарита",
     "description": "Самая известная итальянская пицца с томатным соусом, моцареллой и базиликом.", "time": 20},
    {"name": "Борщ", "query": "Борщ",
     "description": "Традиционный славянский суп с красной свеклой, капустой и мясом. Подается со сметаной.", "time": 90},
    {"name": "Стейк Рибай", "query": "Рибай",
     "description": "Мраморный стейк из говядины с сочной прослойкой жира. Идеально для ужина при свечах.", "time": 30},
    {"name": "Тирамису", "query": "Тирамису",
     "description": "Итальянский десерт с кофе, маскарпоне и какао. Легкий и воздушный.", "time": 45},
    {"name": "Цезарь с курицей", "query": "Салат_Цезарь",
     "description": "Популярный салат с курицей, пармезаном, сухариками и соусом Цезарь.", "time": 25},
    {"name": "Лазанья", "query": "Лазанья",
     "description": "Итальянская запеканка из листов теста с мясным соусом болоньезе и бешамелью.", "time": 60},
    {"name": "Утка по-пекински", "query": "Утка_по-пекински",
     "description": "Знаменитое китайское блюдо из утки с хрустящей корочкой, подается с блинами.", "time": 120},
]
