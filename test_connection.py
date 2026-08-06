import asyncio
import aiohttp
from config import BOT_TOKEN, PROXY_URL, READ_TIMEOUT
from urllib.parse import urlparse


async def test_connection():
    print("🔍 Проверка подключения к Telegram API...")

    try:
        async with aiohttp.ClientSession() as session:
            async with session.get("https://www.google.com", timeout=5) as resp:
                if resp.status == 200:
                    print("✅ Интернет работает")
                else:
                    print(f"⚠️ Интернет работает, но статус: {resp.status}")
    except Exception as e:
        print(f"❌ Нет интернета: {e}")
        return False

    try:
        connector = None
        if PROXY_URL:
            print(f"🌐 Используем прокси: {PROXY_URL}")
            parsed = urlparse(PROXY_URL)
            if parsed.scheme.lower() in ("socks5", "socks5h"):
                try:
                    import aiohttp_socks
                    connector = aiohttp_socks.ProxyConnector.from_url(PROXY_URL)
                except ImportError:
                    print("❌ Установите aiohttp-socks: pip install aiohttp-socks")
                    return False
        if connector is None:
            connector = aiohttp.TCPConnector()
            print("🌐 Без прокси")

        timeout = aiohttp.ClientTimeout(total=READ_TIMEOUT)
        async with aiohttp.ClientSession(connector=connector, timeout=timeout) as session:
            url = f"https://api.telegram.org/bot{BOT_TOKEN}/getMe"
            async with session.get(url) as resp:
                data = await resp.json()
                if data.get("ok"):
                    print(f"✅ Telegram API доступен! Бот: @{data['result']['username']}")
                    return True
                else:
                    print(f"❌ Ошибка Telegram API: {data}")
                    return False
    except Exception as e:
        print(f"❌ Не удалось подключиться к Telegram API: {e}")
        return False


if __name__ == "__main__":
    asyncio.run(test_connection())
