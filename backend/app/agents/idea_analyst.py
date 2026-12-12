"""Idea Analyst: structures the concept and calls out unknowns."""
from .shared import ask_llm, words


def base_brief(startup: dict) -> dict:
    idea = startup["description"]
    return {"problem": "The customer problem and its urgency need validation with the intended audience.", "solution": idea,
            "segments": [startup.get("target_audience") or "Target audience has not been specified."],
            "value_proposition": f"Proposed, unvalidated value: address {', '.join(words(idea)[:3]) or 'the problem described in the submission'}.",
            "feasibility": "The idea is not yet validated. Feasibility depends on confirming the problem, customer demand, and willingness to pay.",
            "assumptions": ["The stated problem is frequent and costly enough to motivate a purchase."],
            "missing_information": ["Customer interview or survey evidence", "Competitor shortlist", "Willingness to pay"]}


async def run_idea(startup: dict) -> dict:
    return await ask_llm("idea_analyst", {"startup": startup}, base_brief(startup))
