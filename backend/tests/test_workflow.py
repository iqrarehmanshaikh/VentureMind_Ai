import asyncio

from app import workflow


def test_workflow_executes_parallel_research_and_assembles_report(monkeypatch):
    async def idea(startup):
        return {"problem": "A testable customer problem"}

    async def market(startup, brief):
        return {"sources": [], "competitors": []}

    async def customers(startup, brief):
        return {"personas": []}

    async def finance(startup, brief, market_result):
        return {"pricing_scenarios": []}

    async def critic(startup, findings):
        return {"decision": "REVISE", "rationale": "Validate demand", "revisions_requested": [], "roadmap": []}

    monkeypatch.setattr(workflow, "run_idea", idea)
    monkeypatch.setattr(workflow, "run_market", market)
    monkeypatch.setattr(workflow, "run_customers", customers)
    monkeypatch.setattr(workflow, "run_finance", finance)
    monkeypatch.setattr(workflow, "run_critic", critic)
    result = asyncio.run(workflow.build_workflow().ainvoke({"startup": {"startup_name": "Test"}, "revision_count": 0}))
    assert result["market_research"]["competitors"] == []
    assert result["customer_analysis"]["personas"] == []
    assert result["report"]["feasibility_decision"] == "REVISE"


def test_revision_routing_is_bounded_to_two_passes():
    state = {"revision_count": 2, "strategy": {"decision": "REVISE", "revisions_requested": [{"agent": "idea_analyst"}]}}
    assert workflow.critic_route(state) == "report"
