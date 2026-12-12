"""Customer Intelligence: personas, needs, and validation plan."""
from .shared import ask_llm


async def run_customers(startup: dict, brief: dict) -> dict:
    fallback = {"segments": brief.get("segments", []), "pain_points": ["The actual difficulty and cost of the current workaround have not been confirmed."], "needs": ["Customer needs must be confirmed through interviews or observed behavior."], "buying_behavior": ["Purchase process, budget owner, and willingness to pay are not yet known."], "personas": [{"name": "Primary buyer hypothesis", "needs": ["Solve the stated problem"], "pains": ["The current workaround has not been researched"], "channels": ["Customer interviews", "Industry communities"], "buying_behavior": "Not yet validated", "hypothesis": True}],
                "interview_questions": ["Tell me about the last time you faced this problem.", "What do you use today, and what does it cost you?", "How would you decide whether to pay for a solution?"],
                "validation_gaps": ["No customer research data was supplied; personas are hypotheses"]}
    return await ask_llm("customer_intelligence", {"startup": startup, "brief": brief}, fallback)
