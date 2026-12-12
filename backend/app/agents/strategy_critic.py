"""Strategy & Critic: decision, evidence gaps, risk review, and roadmap."""
from .shared import ask_llm


async def run_critic(startup: dict, results: dict) -> dict:
    fallback = {"business_feasibility": "Feasibility is uncertain until customer demand, competitive alternatives, and real operating costs are validated.",
                "decision": "REVISE", "rationale": "The concept needs customer validation and market evidence before an investment decision.",
                "swot": {"strengths": ["A startup concept has been described."],
                         "weaknesses": ["Customer demand and willingness to pay are unvalidated."],
                         "opportunities": ["Potential market opportunities need evidence before they can be confirmed."],
                         "threats": ["Competitor and market threats need further research."]},
                "strengths": ["Clear initial concept provided"], "risks": ["Demand, differentiation and willingness to pay are unvalidated"],
                "evidence_gaps": ["No primary customer evidence", "Market claims require source review"], "contradictions": [],
                "recommendations": ["Interview target customers about the last time they faced the problem.",
                                    "Compare current alternatives and collect verifiable price evidence.",
                                    "Revisit the decision after testing a small pilot and its real costs."],
                "revisions_requested": [], "roadmap": [
                    {"days": "1–30", "focus": "Validate the problem", "actions": ["Interview 15 target customers", "Document current alternatives and spend"]},
                    {"days": "31–60", "focus": "Test the offer", "actions": ["Prototype the core workflow", "Run a landing page or paid pilot test"]},
                    {"days": "61–90", "focus": "Review evidence", "actions": ["Measure conversion, retention and delivery cost", "Revisit pricing and go/no-go decision"]}]}
    return await ask_llm("strategy_critic", {"startup": startup, "findings": results}, fallback)


async def revise_finding(agent: str, startup: dict, finding: dict, feedback: str) -> dict:
    if agent not in ("idea_analyst", "market_researcher", "customer_intelligence", "financial_analyst"):
        return finding
    fallback = {**finding, "revision_note": feedback}
    return await ask_llm(agent, {"startup": startup, "previous_finding": finding, "critic_feedback": feedback,
                                 "task": "Revise the finding where feedback is justified; preserve facts and disclose remaining uncertainty."}, fallback)
