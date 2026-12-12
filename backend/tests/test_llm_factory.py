import asyncio

from app.config import settings
from app.core import llm_factory
from app.core.llm_factory import ProviderFailure
from app.agent_schemas import IdeaAnalysis


class FakeClient:
    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False


def test_provider_fallback_uses_priority_and_validates(monkeypatch):
    monkeypatch.setattr(settings, "groq_api_key", "groq-test")
    monkeypatch.setattr(settings, "gemini_api_key", "gemini-test")
    monkeypatch.setattr(settings, "openrouter_api_key", "router-test")
    monkeypatch.setattr(llm_factory.httpx, "AsyncClient", lambda **kwargs: FakeClient())
    calls = []

    async def mocked_post(client, provider, key, model, system, context):
        calls.append(provider)
        if provider == "Groq":
            raise ProviderFailure("temporary outage")
        return '{"problem":"Validated market need","solution":"A focused product"}'

    monkeypatch.setattr(llm_factory, "_post_json", mocked_post)
    result = asyncio.run(llm_factory.generate_structured("idea_analyst", "system", {}, IdeaAnalysis))
    assert calls == ["Groq", "Gemini"]
    assert result["problem"] == "Validated market need"


def test_missing_keys_are_reported_without_provider_calls(monkeypatch):
    monkeypatch.setattr(settings, "groq_api_key", "")
    monkeypatch.setattr(settings, "gemini_api_key", "")
    monkeypatch.setattr(settings, "openrouter_api_key", "")
    try:
        asyncio.run(llm_factory.generate_structured("idea_analyst", "system", {}, IdeaAnalysis))
    except ProviderFailure as exc:
        assert "No LLM provider is configured" in str(exc)
    else:
        raise AssertionError("Expected missing provider configuration to be reported")
