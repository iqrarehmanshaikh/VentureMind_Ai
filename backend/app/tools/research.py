"""External market research integration."""
import httpx

from ..config import settings

async def search_web(query: str) -> list[dict]:
    if not settings.tavily_api_key:
        return []
    try:
        async with httpx.AsyncClient(timeout=25) as client:
            response = await client.post("https://api.tavily.com/search", json={"api_key": settings.tavily_api_key, "query": query, "search_depth": "basic", "max_results": 6, "include_answer": False})
            response.raise_for_status()
            return response.json().get("results", [])
    except Exception:
        return []
