import aiohttp
import re
from config import WIKIPEDIA_API_URL, USER_AGENT
from typing import Optional, Dict, Any


class WikipediaService:
    @staticmethod
    async def search_dish(query: str) -> Optional[Dict[str, Any]]:
        """Поиск блюда в Wikipedia и получение краткого описания"""
        try:
            async with aiohttp.ClientSession() as session:
                search_params = {
                    "action": "query",
                    "list": "search",
                    "srsearch": query,
                    "format": "json",
                    "utf8": 1,
                    "srlimit": 1
                }
                headers = {"User-Agent": USER_AGENT}

                async with session.get(WIKIPEDIA_API_URL, params=search_params, headers=headers, timeout=10) as resp:
                    data = await resp.json()
                    if not data.get("query", {}).get("search"):
                        return None
                    page_title = data["query"]["search"][0]["title"]

                extract_params = {
                    "action": "query",
                    "prop": "extracts|pageimages",
                    "exintro": 1,
                    "explaintext": 1,
                    "titles": page_title,
                    "format": "json",
                    "utf8": 1,
                    "pithumbsize": 500
                }
                async with session.get(WIKIPEDIA_API_URL, params=extract_params, headers=headers, timeout=10) as resp:
                    data = await resp.json()
                    pages = data.get("query", {}).get("pages", {})
                    page_data = next(iter(pages.values()))

                    description = page_data.get("extract", "").strip()
                    if description:
                        sentences = re.split(r"[.!?]", description)
                        if sentences:
                            description = sentences[0] + "."
                        if len(description) > 250:
                            description = description[:250] + "..."

                    image_url = None
                    if "thumbnail" in page_data:
                        image_url = page_data["thumbnail"].get("source")

                    return {
                        "title": page_title,
                        "description": description or "Классическое блюдо с богатой историей.",
                        "image_url": image_url
                    }
        except Exception:
            return None
