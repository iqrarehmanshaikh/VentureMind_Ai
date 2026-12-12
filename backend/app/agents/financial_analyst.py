"""Financial Analyst: short, currency-aware planning estimates."""
import re
from .shared import ask_llm


async def run_finance(startup: dict, brief: dict, market: dict) -> dict:
    currency = startup.get("currency", "PKR")
    budget = float(startup.get("budget", 0) or 0)
    budget_label = f"{currency} {budget:,.0f}" if budget else f"No budget amount was supplied in {currency}."
    fallback = {"revenue_models": [], "pricing_scenarios": [],
                "startup_costs": f"A cost estimate is unavailable because no AI provider responded. Your stated budget is {budget_label}.",
                "pricing_strategy": "A pricing estimate is unavailable until an AI provider can review the idea and market evidence.",
                "revenue_projections": "A revenue estimate is unavailable until an AI provider can review the idea and budget.",
                "expenses_profit": "An expense and profit estimate is unavailable until an AI provider can review the idea and budget.",
                "break_even_analysis": "A break-even estimate is unavailable until an AI provider can review the idea and budget.",
                "assumptions": [f"All requested estimates should use {currency}; the available budget is {budget_label}."],
                "risks": ["AI-generated cost and revenue estimates are rough planning figures and should be checked against local quotes."]}
    analysis = await ask_llm("financial_analyst", {"startup": startup, "brief": brief, "market": market,
                                 "requested_currency": currency, "budget": budget}, fallback)
    analysis["currency"] = currency
    money_fields = ("startup_costs", "pricing_strategy", "revenue_projections", "expenses_profit", "break_even_analysis")
    currency_markers = re.compile(r"\b(?:USD|PKR|EUR|GBP|INR|AED|SAR|CAD|AUD|Rs\.?|rupees?|US dollars?)\b|\$", re.IGNORECASE)
    accepted = {"PKR": {"PKR", "RS", "RS.", "RUPEE", "RUPEES"},
                "USD": {"USD", "US DOLLAR", "US DOLLARS", "$"}}[currency]
    for key in money_fields:
        value = str(analysis.get(key) or fallback[key])
        markers = [marker.upper() for marker in currency_markers.findall(value)]
        if any(marker not in accepted for marker in markers):
            value = f"This estimate was omitted because the response used a different currency. Please rerun with {currency} selected."
        else:
            if currency == "PKR":
                value = re.sub(r"\b(?:Rs\.?|rupees?)\b", "PKR", value, flags=re.IGNORECASE)
            elif currency == "USD":
                value = re.sub(r"\bUS dollars?\b", "USD", value, flags=re.IGNORECASE)
        if not markers:
            value = f"{currency}: {value}"
        analysis[key] = value
    analysis["assumptions"] = list(dict.fromkeys(fallback["assumptions"] + analysis.get("assumptions", [])))
    return analysis
