from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict


class StartupCreate(BaseModel):
    startup_name: str = Field(min_length=2, max_length=180)
    description: str = Field(min_length=20, max_length=12000)
    country: str = Field(default="", max_length=120)
    industry: str = Field(default="", max_length=120)
    target_audience: str = Field(default="", max_length=2000)
    budget: float = Field(default=0, ge=0, le=1_000_000_000)
    currency: Literal["PKR", "USD"] = "PKR"
    business_stage: str = Field(default="Idea", max_length=80)
    preferred_business_model: str = Field(default="", max_length=120)
    additional_information: str = Field(default="", max_length=5000)


class StartupRead(StartupCreate):
    id: int
    user_id: int
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class AnalysisRead(BaseModel):
    id: int
    startup_id: int
    status: str
    progress: int
    current_task: str
    results: dict
    errors: list
    revision_count: int
    created_at: datetime
    completed_at: datetime | None
    model_config = ConfigDict(from_attributes=True)
