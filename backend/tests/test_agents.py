import asyncio

from app.agents import customer_intelligence, financial_analyst, idea_analyst, market_researcher, strategy_critic


def test_idea_analyst_uses_explicit_fallback(monkeypatch):
    async def fallback(agent, context, result):
        assert agent == "idea_analyst"
        return result

    monkeypatch.setattr(idea_analyst, "ask_llm", fallback)
    result = asyncio.run(idea_analyst.run_idea({"description": "A tool for independent retailers", "target_audience": "Retailers"}))
    assert result["segments"] == ["Retailers"]
    assert result["missing_information"]


def test_market_researcher_preserves_only_real_search_sources(monkeypatch):
    async def search(query):
        return [{"title": "Search result", "url": "https://example.org", "content": "Observed result"}]

    async def use_fallback(agent, context, fallback):
        assert agent == "market_researcher"
        assert context["search_results"][0]["url"] == "https://example.org"
        return fallback

    monkeypatch.setattr(market_researcher, "search_web", search)
    monkeypatch.setattr(market_researcher, "ask_llm", use_fallback)
    result = asyncio.run(market_researcher.run_market({"description": "Retail software", "industry": "Retail", "country": "Pakistan"}, {}))
    assert result["sources"][0]["url"] == "https://example.org"


def test_customer_agent_marks_personas_as_hypotheses(monkeypatch):
    async def use_fallback(agent, context, fallback):
        return fallback

    monkeypatch.setattr(customer_intelligence, "ask_llm", use_fallback)
    result = asyncio.run(customer_intelligence.run_customers({"target_audience": "Retailers"}, {"segments": ["Retailers"]}))
    assert result["personas"][0]["hypothesis"] is True


def test_financial_agent_uses_selected_currency_and_rejects_mismatched_estimate(monkeypatch):
    async def alter_numbers(agent, context, fallback):
        assert context["requested_currency"] == "PKR"
        assert context["budget"] == 10000
        return {**fallback, "startup_costs": "Approx. PKR 8,000 for setup.",
                "revenue_projections": "USD 1,000 monthly", "assumptions": ["LLM assumption"]}

    monkeypatch.setattr(financial_analyst, "ask_llm", alter_numbers)
    result = asyncio.run(financial_analyst.run_finance({"budget": 10000, "currency": "PKR"}, {"revenue_models": []}, {}))
    assert result["pricing_scenarios"] == []
    assert "PKR 8,000" in result["startup_costs"]
    assert "different currency" in result["revenue_projections"]
    assert "LLM assumption" in result["assumptions"]


def test_critic_always_returns_a_concrete_decision(monkeypatch):
    async def use_fallback(agent, context, fallback):
        return fallback

    monkeypatch.setattr(strategy_critic, "ask_llm", use_fallback)
    result = asyncio.run(strategy_critic.run_critic({}, {}))
    assert result["decision"] in {"GO", "REVISE", "NO-GO"}
    assert result["roadmap"]
