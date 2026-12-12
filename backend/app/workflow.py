"""LangGraph workflow: parallel research, deterministic finance, bounded review."""
from typing import Any, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from .agents import run_idea, run_market, run_customers, run_finance, run_critic, revise_finding
from .config import settings
from .reports import make_report


class AnalysisState(TypedDict, total=False):
    startup: dict[str, Any]
    idea_analysis: dict
    market_research: dict
    customer_analysis: dict
    financial_analysis: dict
    strategy: dict
    report: dict
    revision_count: int


async def idea_node(state: AnalysisState):
    return {"idea_analysis": await run_idea(state["startup"])}


async def market_node(state: AnalysisState):
    return {"market_research": await run_market(state["startup"], state["idea_analysis"])}


async def customer_node(state: AnalysisState):
    return {"customer_analysis": await run_customers(state["startup"], state["idea_analysis"])}


async def finance_node(state: AnalysisState):
    return {"financial_analysis": await run_finance(state["startup"], state["idea_analysis"], state.get("market_research", {}))}


async def critic_node(state: AnalysisState):
    findings = {key: state.get(key, {}) for key in ("idea_analysis", "market_research", "customer_analysis", "financial_analysis")}
    strategy = await run_critic(state["startup"], findings)
    strategy["revision_count"] = state.get("revision_count", 0)
    return {"strategy": strategy}


async def revision_node(state: AnalysisState):
    strategy = state.get("strategy", {})
    targets = strategy.get("revisions_requested", [])[:2]
    updated = {}
    for item in targets:
        agent = item.get("agent", "")
        slot = {"idea_analyst": "idea_analysis", "market_researcher": "market_research",
                "customer_intelligence": "customer_analysis", "financial_analyst": "financial_analysis"}.get(agent)
        if slot:
            updated[slot] = await revise_finding(agent, state["startup"], state.get(slot, {}), str(item.get("feedback", "")))
    return {**updated, "revision_count": state.get("revision_count", 0) + 1}


def critic_route(state: AnalysisState):
    strategy = state.get("strategy", {})
    requested = strategy.get("revisions_requested", [])
    if state.get("revision_count", 0) < 2 and strategy.get("decision") == "REVISE" and requested:
        return "revise"
    return "report"


async def report_node(state: AnalysisState):
    results = {key: state.get(key, {}) for key in ("idea_analysis", "market_research", "customer_analysis", "financial_analysis")}
    return {"report": make_report(state["startup"], results, state.get("strategy", {}))}


def build_workflow(checkpointer=None):
    graph = StateGraph(AnalysisState)
    graph.add_node("idea_analyst", idea_node)
    graph.add_node("market_researcher", market_node)
    graph.add_node("customer_intelligence", customer_node)
    graph.add_node("financial_analyst", finance_node)
    graph.add_node("strategy_critic", critic_node)
    graph.add_node("revision", revision_node)
    graph.add_node("report", report_node)
    graph.add_edge(START, "idea_analyst")
    graph.add_edge("idea_analyst", "market_researcher")
    graph.add_edge("idea_analyst", "customer_intelligence")
    graph.add_edge(["market_researcher", "customer_intelligence"], "financial_analyst")
    graph.add_edge("financial_analyst", "strategy_critic")
    graph.add_conditional_edges("strategy_critic", critic_route, {"revise": "revision", "report": "report"})
    graph.add_edge("revision", "strategy_critic")
    graph.add_edge("report", END)
    return graph.compile(checkpointer=checkpointer)


async def run_analysis(startup: dict, on_step=None) -> dict:
    state = {"startup": startup, "revision_count": 0}
    thread_id = str(startup.get("analysis_id", "adhoc"))
    async with AsyncSqliteSaver.from_conn_string(settings.langgraph_checkpoint_path) as checkpointer:
        await checkpointer.setup()
        workflow = build_workflow(checkpointer)
        async for updates in workflow.astream(state, config={"configurable": {"thread_id": thread_id}}, stream_mode="updates"):
            for node_name, values in updates.items():
                state.update(values)
                if on_step:
                    on_step(node_name, values)
    return state
