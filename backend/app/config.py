from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    app_name: str = "VentureMind AI"
    database_url: str = "postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/venturemind_db"
    jwt_secret: str = "development-only-change-this-secret"
    access_token_minutes: int = 60 * 24 * 7
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-120b"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.8-flash"
    openrouter_api_key: str = ""
    openrouter_model: str = "meta-llama/llama-3.3-70b-instruct:free"
    tavily_api_key: str = ""
    frontend_origin: str = "http://localhost:5173"
    langgraph_checkpoint_path: str = "./workflow-checkpoints.sqlite"

    model_config = SettingsConfigDict(env_file=ENV_FILE, env_ignore_empty=True, extra="ignore")


settings = Settings()
