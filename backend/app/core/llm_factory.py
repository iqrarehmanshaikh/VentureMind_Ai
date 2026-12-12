"""Central JSON generation service with Groq, Gemini, then OpenRouter fallback."""
import json
import logging
from typing import Any, Type

import httpx
from pydantic import BaseModel, ValidationError

from ..config import settings

logger = logging.getLogger(__name__)


class ProviderFailure(Exception):
    """An upstream provider error, safe to report without credentials or response body."""


async def _post_json(client: httpx.AsyncClient, provider: str, key: str, model: str,
                     system: str, context: dict[str, Any]) -> str:
    prompt = json.dumps(context, ensure_ascii=False, default=str)
    if provider == "Gemini":
        response = await client.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            headers={"x-goog-api-key": key},
            json={"systemInstruction": {"parts": [{"text": system}]},
                  "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                  "generationConfig": {"temperature": 0.25, "responseMimeType": "application/json"}},
        )
        if response.is_error:
            raise ProviderFailure(f"Gemini returned HTTP {response.status_code}")
        data = response.json()
        return "".join(part.get("text", "") for part in data["candidates"][0]["content"]["parts"])

    url = "https://api.groq.com/openai/v1/chat/completions" if provider == "Groq" else "https://openrouter.ai/api/v1/chat/completions"
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    if provider == "OpenRouter":
        headers["HTTP-Referer"] = "https://venturemind.local"
        headers["X-Title"] = "VentureMind AI"
    response = await client.post(url, headers=headers,
        json={"model": model, "temperature": 0.25, "response_format": {"type": "json_object"},
              "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]})
    if response.is_error:
        raise ProviderFailure(f"{provider} returned HTTP {response.status_code}")
    return response.json()["choices"][0]["message"]["content"]


async def generate_structured(agent: str, system: str, context: dict[str, Any],
                              schema: Type[BaseModel]) -> dict[str, Any]:
    """Try configured providers in priority order, validate JSON, and log only provider names."""
    providers = [
        ("Groq", settings.groq_api_key, settings.groq_model),
        ("Gemini", settings.gemini_api_key, settings.gemini_model),
        ("OpenRouter", settings.openrouter_api_key, settings.openrouter_model),
    ]
    configured = [(name, key, model) for name, key, model in providers if key.strip()]
    if not configured:
        raise ProviderFailure("No LLM provider is configured")

    failures: list[str] = []
    async with httpx.AsyncClient(timeout=httpx.Timeout(60.0, connect=10.0)) as client:
        for index, (name, key, model) in enumerate(configured):
            try:
                raw = await _post_json(client, name, key.strip(), model, system, context)
                parsed = json.loads(raw)
                if not isinstance(parsed, dict):
                    raise ValueError("Expected a JSON object")
                validated = schema.model_validate(parsed)
                logger.info("Agent %s completed using %s", agent, name)
                return validated.model_dump(mode="json")
            except (httpx.TimeoutException, httpx.NetworkError) as exc:
                failures.append(f"{name}: {type(exc).__name__}")
                logger.warning("Agent %s provider %s unavailable (%s)", agent, name, type(exc).__name__)
                continue
            except ProviderFailure as exc:
                # ProviderFailure contains only a safe HTTP status, never a response body or key.
                failures.append(f"{name}: {exc}")
                logger.warning("Agent %s provider %s unavailable (%s)", agent, name, exc)
                continue
            except httpx.HTTPStatusError as exc:
                failures.append(f"{name}: HTTP {exc.response.status_code}")
                if exc.response.status_code < 500 and exc.response.status_code != 429:
                    break
            except (json.JSONDecodeError, KeyError, IndexError, ValidationError, ValueError) as exc:
                # The response is malformed for this request; provider switching is unlikely to help.
                failures.append(f"{name}: invalid structured response ({type(exc).__name__})")
                break
            except Exception as exc:
                failures.append(f"{name}: {type(exc).__name__}")
                logger.warning("Agent %s provider %s failed (%s)", agent, name, type(exc).__name__)
                continue
    raise ProviderFailure("Configured providers could not complete this analysis (" + ", ".join(failures) + ")")
