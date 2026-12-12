"""Validated structured outputs shared by the specialist agents."""
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator


class AgentOutput(BaseModel):
    model_config = ConfigDict(extra="allow")


class IdeaAnalysis(AgentOutput):
    problem: str = ""
    solution: str = ""
    segments: list[str] = Field(default_factory=list)
    value_proposition: str = ""
    feasibility: str = ""
    assumptions: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)


class MarketResearch(AgentOutput):
    market_analysis: str = ""
    competitors: list[dict] = Field(default_factory=list)
    trends: list = Field(default_factory=list)
    opportunities: list = Field(default_factory=list)
    threats: list = Field(default_factory=list)
    validation: list = Field(default_factory=list)
    sources: list[dict] = Field(default_factory=list)
    evidence_gaps: list[str] = Field(default_factory=list)


class CustomerIntelligence(AgentOutput):
    segments: list = Field(default_factory=list)
    personas: list[dict] = Field(default_factory=list)
    pain_points: list = Field(default_factory=list)
    needs: list = Field(default_factory=list)
    buying_behavior: list = Field(default_factory=list)
    interview_questions: list[str] = Field(default_factory=list)
    validation_gaps: list[str] = Field(default_factory=list)


class FinancialAnalysis(AgentOutput):
    startup_costs: str = ""
    pricing_strategy: str = ""
    revenue_projections: str = ""
    expenses_profit: str = ""
    break_even_analysis: str = ""
    revenue_models: list = Field(default_factory=list)
    pricing_scenarios: list[dict] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)


class RevisionRequest(AgentOutput):
    agent: str
    feedback: str


class RoadmapItem(AgentOutput):
    days: str
    focus: str
    actions: list[str] = Field(default_factory=list)

    @field_validator("days", mode="before")
    @classmethod
    def normalize_days(cls, value):
        # Models sometimes return numeric day counts (e.g. 30) instead of a
        # label string (e.g. "1–30"). Keep the output schema tolerant of both.
        if isinstance(value, (int, float)):
            return str(value)
        return value


class StrategyReview(AgentOutput):
    decision: Literal["GO", "REVISE", "NO-GO"]
    business_feasibility: str = ""
    rationale: str = ""
    swot: dict = Field(default_factory=dict)
    recommendations: list[str] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    evidence_gaps: list[str] = Field(default_factory=list)
    contradictions: list[str] = Field(default_factory=list)
    revisions_requested: list[RevisionRequest] = Field(default_factory=list)
    roadmap: list[RoadmapItem] = Field(default_factory=list)


OUTPUT_SCHEMAS = {
    "idea_analyst": IdeaAnalysis,
    "market_researcher": MarketResearch,
    "customer_intelligence": CustomerIntelligence,
    "financial_analyst": FinancialAnalysis,
    "strategy_critic": StrategyReview,
}
