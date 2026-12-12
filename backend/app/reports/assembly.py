"""Assemble the five agent findings into a consistent startup report."""
from datetime import datetime, timezone


def make_report(startup: dict, results: dict, critic: dict) -> dict:
    idea = results.get("idea_analysis", {})
    market = results.get("market_research", {})
    customers = results.get("customer_analysis", {})
    finance = results.get("financial_analysis", {})
    decision = critic.get("decision", "REVISE")
    def sentence(value, missing):
        if isinstance(value, str) and value.strip():
            value = value.strip()
            return value if value[-1:] in ".!?" else value + "."
        return missing

    def explain(title, entries, missing):
        if not entries:
            return missing
        clean = [str(item).strip().rstrip(".") for item in entries if str(item).strip()]
        return " ".join(f"{title}: {item}." for item in clean) if clean else missing

    startup_name = startup.get("startup_name", "Startup")
    executive = sentence(critic.get("rationale"), "The review is incomplete because the strategy agent did not provide a decision explanation.")
    swot = critic.get("swot") or {
        "strengths": critic.get("strengths", []),
        "weaknesses": ["Customer demand and willingness to pay are not yet validated."],
        "opportunities": market.get("opportunities", []),
        "threats": market.get("threats", []),
    }
    recommendations = critic.get("recommendations") or critic.get("roadmap", [])

    def compact(value, missing):
        if isinstance(value, dict):
            value = value.get("summary") or value.get("name") or value.get("focus") or value.get("description") or missing
        if isinstance(value, list):
            parts = []
            for item in value[:2]:
                if isinstance(item, dict):
                    identity = item.get("name") or item.get("title") or item.get("summary") or item.get("focus") or ""
                    detail = item.get("summary") or item.get("needs") or item.get("pains")
                    if detail and detail != identity:
                        detail = "; ".join(map(str, detail[:2])) if isinstance(detail, list) else str(detail)
                        identity = f"{identity}: {detail}"
                    parts.append(str(identity))
                elif item:
                    parts.append(str(item))
            value = "; ".join(part for part in parts if part) or missing
        if not isinstance(value, str):
            value = str(value)
        value = " ".join(value.split()).strip()
        return value if value.endswith((".", "!", "?")) else value + "."

    def as_list(value):
        return value if isinstance(value, list) else ([value] if value else [])

    budget = float(startup.get("budget", 0) or 0)
    currency = startup.get("currency", "PKR")
    money_budget = f"{currency} {budget:,.0f}" if budget else f"No budget was entered in {currency}."
    strategy_swot = swot if isinstance(swot, dict) else {}
    agent_summaries = [
        {"name": "Idea Analyst", "items": [
            {"label": "Problem", "text": compact(idea.get("problem"), "The problem still needs to be confirmed with potential customers.")},
            {"label": "Solution", "text": compact(idea.get("solution"), "The proposed solution needs more detail.")},
            {"label": "Audience", "text": compact(idea.get("segments") or startup.get("target_audience"), "The likely audience needs to be identified.")},
            {"label": "Customer value", "text": compact(idea.get("value_proposition"), "The main customer benefit needs to be defined.")},
            {"label": "Feasibility", "text": compact(idea.get("feasibility"), "Feasibility is not yet confirmed.")},
            {"label": "What to check next", "text": compact(idea.get("missing_information"), "Ask potential customers whether they face this problem.")},
        ]},
        {"name": "Market Researcher", "items": [
            {"label": "Market", "text": compact(market.get("market_analysis"), "There is not enough research to describe this market yet.")},
            {"label": "Competitors", "text": compact(market.get("competitors"), "No competitors were confirmed in the available research.")},
            {"label": "Trends", "text": compact(market.get("trends"), "No reliable trend information was found.")},
            {"label": "Opportunities", "text": compact(market.get("opportunities"), "Potential opportunities still need evidence.")},
            {"label": "Threats", "text": compact(market.get("threats"), "Potential threats still need research.")},
            {"label": "Validation", "text": compact(market.get("validation"), "Customer demand has not been confirmed.")},
        ]},
        {"name": "Customer Intelligence", "items": [
            {"label": "Customer groups", "text": compact(customers.get("segments"), "Likely customer groups need validation.")},
            {"label": "Customer profile", "text": compact(customers.get("personas"), "A customer profile is not yet supported by research.")},
            {"label": "Pain points", "text": compact(customers.get("pain_points"), "Customer pain points need interviews to confirm.")},
            {"label": "Needs", "text": compact(customers.get("needs"), "Customer needs have not been confirmed.")},
            {"label": "Buying behavior", "text": compact(customers.get("buying_behavior"), "How customers choose and pay is not yet known.")},
            {"label": "What to check next", "text": compact(customers.get("validation_gaps"), "Interview potential customers to check these assumptions.")},
        ]},
        {"name": "Financial Analyst", "items": [
            {"label": "Your budget", "text": f"Your available budget is {money_budget}."},
            {"label": "Start-up costs", "text": compact(finance.get("startup_costs"), "A start-up cost estimate is not available.")},
            {"label": "Pricing", "text": compact(finance.get("pricing_strategy"), "A pricing estimate is not available.")},
            {"label": "Revenue", "text": compact(finance.get("revenue_projections"), "A revenue estimate is not available.")},
            {"label": "Expenses and profit", "text": compact(finance.get("expenses_profit"), "An expense and profit estimate is not available.")},
            {"label": "Break-even", "text": compact(finance.get("break_even_analysis"), "A break-even estimate is not available.")},
        ]},
        {"name": "Strategy & Critic", "items": [
            {"label": "Strengths and gaps", "text": compact(as_list(strategy_swot.get("strengths")) + as_list(strategy_swot.get("weaknesses")), "Strengths and gaps still need review.")},
            {"label": "Main risk", "text": compact(critic.get("risks"), "Main risks still need review.")},
            {"label": "Feasibility", "text": compact(critic.get("business_feasibility"), "Business feasibility is not yet confirmed.")},
            {"label": "Next step", "text": compact(critic.get("recommendations"), "Validate the idea with potential customers.")},
            {"label": "Evidence still needed", "text": compact(critic.get("evidence_gaps"), "Gather customer and competitor evidence.")},
            {"label": "Decision", "text": f"The current recommendation is {decision}.", "decision": True},
        ]},
    ]
    sections = {
        "idea": {
            "problem_and_solution": f"Problem identification: {sentence(idea.get('problem'), 'The problem is not yet clearly defined from the information supplied')} Proposed solution: {sentence(idea.get('solution'), 'The solution has not yet been described')}",
            "target_audience": explain("The proposed audience is", idea.get("segments") or [startup.get("target_audience", "")], "A target audience has not been specified."),
            "unique_value_proposition": sentence(idea.get("value_proposition"), "A distinct value proposition has not yet been established."),
            "feasibility": sentence(idea.get("feasibility"), "Feasibility remains uncertain until the problem and demand are validated."),
        },
        "market": {
            "analysis": sentence(market.get("market_analysis"), "There is not enough sourced evidence to describe the market size or demand."),
            "competitors": market.get("competitors", []), "trends": market.get("trends", []),
            "opportunities": market.get("opportunities", []), "threats": market.get("threats", []),
            "validation": market.get("validation", []), "sources": market.get("sources", []),
            "evidence_gaps": market.get("evidence_gaps", []),
        },
        "customers": {
            "segments": customers.get("segments", []), "personas": customers.get("personas", []),
            "pain_points": customers.get("pain_points", []), "needs": customers.get("needs", []),
            "buying_behavior": customers.get("buying_behavior", []),
            "validation": customers.get("validation_gaps", []),
            "summary": explain("Customer research still needs to confirm", customers.get("validation_gaps", []), "Customer evidence gaps were not recorded."),
        },
        "financials": {
            "startup_costs": sentence(finance.get("startup_costs"), "Startup cost figures were not provided."),
            "pricing_strategy": sentence(finance.get("pricing_strategy"), "Pricing needs evidence from customers and comparable offers."),
            "revenue_projections": sentence(finance.get("revenue_projections"), "Revenue projections cannot be supported with the current inputs."),
            "expenses_profit": sentence(finance.get("expenses_profit"), "Expenses and profit cannot be calculated with the current inputs."),
            "break_even_analysis": sentence(finance.get("break_even_analysis"), "Break-even needs price, per-sale cost, and monthly fixed costs."),
            "scenarios": finance.get("pricing_scenarios", []), "assumptions": finance.get("assumptions", []),
        },
        "strategy": {
            "decision": decision,
            "business_feasibility": sentence(critic.get("business_feasibility"), "Business feasibility remains uncertain until the evidence gaps are addressed."),
            "rationale": executive, "swot": swot,
            "risks": critic.get("risks", []), "recommendations": recommendations,
            "evidence_gaps": critic.get("evidence_gaps", []), "roadmap": critic.get("roadmap", []),
        },
    }
    return {
        "startup": {"name": startup.get("startup_name", "Startup"), "industry": startup.get("industry", ""),
                    "country": startup.get("country", ""), "target_audience": startup.get("target_audience", ""),
                    "preferred_business_model": startup.get("preferred_business_model", ""),
                    "additional_information": startup.get("additional_information", "")},
        "executive_summary": f"{decision}: {executive}",
        "feasibility_decision": decision,
        "report_sections": sections,
        "agent_summaries": agent_summaries,
        "problem_and_solution": {"problem": idea.get("problem", ""), "solution": idea.get("solution", "")},
        "value_proposition": idea.get("value_proposition", ""),
        "target_market": idea.get("segments", []),
        "idea_analysis": idea,
        "market_research": market,
        "customer_analysis": customers,
        "financial_analysis": finance,
        "currency": currency,
        "strategy": critic,
        "assumptions": idea.get("assumptions", []) + finance.get("assumptions", []),
        "glossary": {
            "Unique value proposition": "The specific benefit that makes the offer useful and distinct for its intended customers.",
            "Break-even": "The sales level at which revenue covers costs, leaving neither a profit nor a loss.",
            "Variable cost": "A cost that changes when one more unit or service is delivered.",
            "Fixed cost": "A recurring cost that stays broadly similar as sales volume changes.",
            "SWOT": "A structured review of strengths, weaknesses, opportunities, and threats.",
            "Market validation": "Checking real customer behavior and evidence to see whether demand exists.",
        },
        "limitations": ["This analysis is decision support and does not guarantee commercial results.",
                        "Market findings rely on the sources listed in the report; missing sources mean no live evidence was available.",
                        "Customer personas and assumptions are hypotheses until confirmed through primary research."],
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
