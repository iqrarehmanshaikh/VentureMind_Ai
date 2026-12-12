import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app


@pytest.fixture
def client():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    test_sessions = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    app.state.test_sessions = test_sessions

    def override_db():
        with test_sessions() as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_authenticated_startup_create_update_delete_flow(client):
    response = client.post("/api/auth/register", json={
        "name": "Test Founder", "email": "founder@example.com", "password": "long-password-123",
    })
    assert response.status_code == 201, response.text
    headers = {"Authorization": f"Bearer {response.json()['access_token']}"}

    startup = client.post("/api/startups", headers=headers, json={
        "startup_name": "Market Notes", "description": "A research workspace for independent shops.",
        "preferred_business_model": "Subscription", "additional_information": "Pilot in Lahore",
    })
    assert startup.status_code == 201
    startup_id = startup.json()["id"]
    assert startup.json()["preferred_business_model"] == "Subscription"
    assert startup.json()["currency"] == "PKR"

    updated = client.put(f"/api/startups/{startup_id}", headers=headers, json={
        "startup_name": "Market Notes Plus", "description": "A research workspace for independent shops.",
        "preferred_business_model": "Usage-based",
    })
    assert updated.status_code == 200
    assert updated.json()["preferred_business_model"] == "Usage-based"

    assert client.get("/api/startups", headers=headers).status_code == 200
    assert client.delete(f"/api/startups/{startup_id}", headers=headers).status_code == 204
    assert client.get(f"/api/startups/{startup_id}", headers=headers).status_code == 404


def test_full_analysis_fallback_workflow_persists_report_and_agent_outputs(client, monkeypatch):
    from pathlib import Path
    from app import main

    checkpoint_dir = Path(__file__).resolve().parents[1] / ".tmp"
    checkpoint_dir.mkdir(exist_ok=True)
    monkeypatch.setattr(main, "SessionLocal", app.state.test_sessions)
    monkeypatch.setattr(main.settings, "langgraph_checkpoint_path", str(checkpoint_dir / "api-workflow-test.sqlite"))
    auth = client.post("/api/auth/register", json={
        "name": "Workflow Founder", "email": "workflow@example.com", "password": "long-password-123",
    })
    assert auth.status_code == 201, auth.text
    headers = {"Authorization": f"Bearer {auth.json()['access_token']}"}
    startup = client.post("/api/startups", headers=headers, json={
        "startup_name": "Local Workflow", "description": "A service that helps independent shops manage stock.",
        "industry": "Retail", "country": "Pakistan", "target_audience": "Independent shops",
        "budget": 10000, "currency": "USD",
    })
    assert startup.status_code == 201, startup.text

    run = client.post(f"/api/startups/{startup.json()['id']}/analyze", headers=headers)
    assert run.status_code == 202, run.text
    analysis_id = run.json()["id"]
    completed = client.get(f"/api/analysis/{analysis_id}", headers=headers)
    assert completed.json()["status"] == "completed"
    report = client.get(f"/api/analysis/{analysis_id}/report", headers=headers)
    assert report.status_code == 200
    assert report.json()["feasibility_decision"] == "REVISE"
    assert report.json()["currency"] == "USD"
    assert "USD 10,000" in report.json()["agent_summaries"][3]["items"][0]["text"]
    assert {"idea", "market", "customers", "financials", "strategy"} <= set(report.json()["report_sections"])
    assert report.json()["report_sections"]["financials"]["scenarios"] == []
    assert "Break-even" in report.json()["glossary"]
    agents = client.get(f"/api/analysis/{analysis_id}/agents", headers=headers)
    assert agents.status_code == 200
    assert len(agents.json()) == 5
    assert all(agent["status"] == "completed" and agent["output"] for agent in agents.json())
    pdf = client.get(f"/api/analysis/{analysis_id}/export", headers=headers)
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")
