"""Market Researcher: evidence backed competitor and market scan."""
from .shared import ask_llm, words
from ..tools.research import search_web


async def run_market(startup: dict, brief: dict) -> dict:
    query = f"{startup.get('industry','')} {startup.get('country','')} competitors {' '.join(words(startup['description'])[:3])}"
    results = await search_web(query)
    context = {"startup": startup, "brief": brief,
               "search_results": [{"title": r.get("title"), "url": r.get("url"), "snippet": r.get("content", "")[:1000]} for r in results]}
    fallback = {"market_analysis": "Available search results are summarized below. This scan does not establish total market size or prove customer demand.", "competitors": [], "trends": ["No sourced market trend evidence was available for this analysis."], "opportunities": ["No evidence-backed market opportunity has been verified yet."], "threats": ["Market threats have not been assessed with enough sourced evidence."], "validation": ["Market demand has not been validated with primary customer evidence."],
                "sources": [{"title": r.get("title", "Research result"), "url": r.get("url", ""), "snippet": r.get("content", "")[:400]} for r in results],
                "evidence_gaps": ["Add customer and competitor interviews to verify market demand"]}
    if not results:
        fallback["evidence_gaps"].insert(0, "Live web research unavailable: configure TAVILY_API_KEY")
    return await ask_llm("market_researcher", context, fallback)
