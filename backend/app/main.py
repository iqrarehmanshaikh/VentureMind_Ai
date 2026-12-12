import asyncio
from datetime import datetime, timezone
import json
import logging
import time
from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Response
from fastapi import status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from .config import settings
from .database import SessionLocal, get_db
from .database.models import Analysis, AgentOutput, Feedback, FinancialModel, Report, ResearchSource, Startup, User
from .schemas import AnalysisRead, LoginRequest, RegisterRequest, StartupCreate, StartupRead, TokenResponse
from .security import create_access_token, current_user, hash_password, verify_password
from .workflow import run_analysis
from .reports.pdf import render_report_pdf

logger = logging.getLogger(__name__)

app = FastAPI(title=settings.app_name, version="1.0.0", description="Multi-agent startup intelligence and feasibility analysis")
allowed_origins = {
    settings.frontend_origin.strip().rstrip("/"),
    "https://frontend-production-286b0bb3.up.railway.app",
}
app.add_middleware(CORSMiddleware, allow_origins=sorted(allowed_origins), allow_credentials=True, allow_methods=["*"], allow_headers=["*"])


def owned_startup(db: Session, startup_id: int, user_id: int) -> Startup:
    startup = db.query(Startup).filter(Startup.id == startup_id, Startup.user_id == user_id).first()
    if not startup:
        raise HTTPException(404, "Startup not found")
    return startup


def owned_analysis(db: Session, analysis_id: int, user_id: int) -> Analysis:
    analysis = (db.query(Analysis).join(Startup).filter(Analysis.id == analysis_id, Startup.user_id == user_id).first())
    if not analysis:
        raise HTTPException(404, "Analysis not found")
    return analysis


async def execute_analysis(analysis_id: int, startup_data: dict):
    db = SessionLocal()
    started = time.monotonic()
    try:
        analysis = db.get(Analysis, analysis_id)
        if not analysis or analysis.status == "cancelled":
            return
        analysis.status, analysis.progress, analysis.current_task = "running", 5, "Structuring the idea"
        analysis.agent_statuses = {"idea_analyst": "running", "market_researcher": "queued",
                                   "customer_intelligence": "queued", "financial_analyst": "queued",
                                   "strategy_critic": "queued"}
        analysis.started_at = datetime.now(timezone.utc)
        db.commit()
        def progress(node_name: str, values: dict):
            progress_values = {"idea_analyst": (15, "Structuring the idea"), "market_researcher": (42, "Researching competitors and market signals"),
                               "customer_intelligence": (42, "Mapping customer segments and validation questions"),
                               "financial_analyst": (67, "Modeling pricing and break-even scenarios"),
                               "strategy_critic": (84, "Critically reviewing the findings"), "revision": (88, "Revising findings from critic feedback"), "report": (96, "Assembling the report")}
            value = progress_values.get(node_name)
            if value:
                with SessionLocal() as progress_db:
                    item = progress_db.get(Analysis, analysis_id)
                    if item and item.status != "cancelled":
                        item.progress, item.current_task = value
                        statuses = dict(item.agent_statuses or {})
                        slots = {"idea_analyst": ("idea_analyst", "idea_analysis"),
                                 "market_researcher": ("market_researcher", "market_research"),
                                 "customer_intelligence": ("customer_intelligence", "customer_analysis"),
                                 "financial_analyst": ("financial_analyst", "financial_analysis"),
                                 "strategy_critic": ("strategy_critic", "strategy")}
                        if node_name in slots:
                            agent_key, output_key = slots[node_name]
                            statuses[agent_key] = "completed"
                            output = values.get(output_key, {})
                            saved = progress_db.query(AgentOutput).filter_by(analysis_id=analysis_id, agent_name=agent_key).first()
                            if saved:
                                saved.output = output
                            else:
                                progress_db.add(AgentOutput(analysis_id=analysis_id, agent_name=agent_key, output=output))
                            if node_name == "idea_analyst":
                                statuses["market_researcher"] = statuses["customer_intelligence"] = "running"
                            elif node_name in ("market_researcher", "customer_intelligence") and all(statuses.get(key) == "completed" for key in ("market_researcher", "customer_intelligence")):
                                statuses["financial_analyst"] = "running"
                            elif node_name == "financial_analyst":
                                statuses["strategy_critic"] = "running"
                            elif node_name == "strategy_critic":
                                strategy = values.get("strategy", {})
                                if item.revision_count < 2 and strategy.get("decision") == "REVISE":
                                    for requested in strategy.get("revisions_requested", [])[:2]:
                                        target = requested.get("agent")
                                        if target in statuses:
                                            statuses[target] = "running"
                        elif node_name == "revision":
                            revised = {"idea_analysis": "idea_analyst", "market_research": "market_researcher",
                                       "customer_analysis": "customer_intelligence", "financial_analysis": "financial_analyst"}
                            item.revision_count = values.get("revision_count", item.revision_count)
                            for output_key, agent_key in revised.items():
                                if output_key in values:
                                    statuses[agent_key] = "completed"
                                    saved = progress_db.query(AgentOutput).filter_by(analysis_id=analysis_id, agent_name=agent_key).first()
                                    if saved:
                                        saved.output = values[output_key]
                            statuses["strategy_critic"] = "running"
                        item.agent_statuses = statuses
                        progress_db.commit()
        startup_data["analysis_id"] = analysis_id
        state = await run_analysis(startup_data, progress)
        current = db.get(Analysis, analysis_id)
        if not current or current.status == "cancelled":
            return
        outputs = {
            "idea_analyst": state.get("idea_analysis", {}),
            "market_researcher": state.get("market_research", {}),
            "customer_intelligence": state.get("customer_analysis", {}),
            "financial_analyst": state.get("financial_analysis", {}),
            "strategy_critic": state.get("strategy", {}),
        }
        for name, output in outputs.items():
            saved = db.query(AgentOutput).filter_by(analysis_id=analysis_id, agent_name=name).first()
            if saved:
                saved.output, saved.status = output, "completed"
            else:
                db.add(AgentOutput(analysis_id=analysis_id, agent_name=name, output=output, execution_time=round((time.monotonic() - started) / 5, 2)))
        market_sources = outputs["market_researcher"].get("sources", [])
        for source in market_sources:
            url = str(source.get("url", "")).strip()
            if url.startswith(("https://", "http://")):
                db.add(ResearchSource(analysis_id=analysis_id, title=str(source.get("title", "Research source"))[:300],
                                      url=url, snippet=str(source.get("snippet", ""))[:4000]))
        db.add(FinancialModel(analysis_id=analysis_id, model=outputs["financial_analyst"]))
        current.results = state.get("report", {})
        db.add(Report(analysis_id=analysis_id, content=current.results))
        current.revision_count = state.get("revision_count", 0)
        current.agent_statuses = {name: "completed" for name in outputs}
        current.status, current.progress, current.current_task = "completed", 100, "Report ready"
        current.completed_at = datetime.now(timezone.utc)
        db.commit()
    except Exception as exc:
        logger.error("Analysis %s failed (%s)", analysis_id, type(exc).__name__)
        db.rollback()
        current = db.get(Analysis, analysis_id)
        if current:
            current.status, current.current_task = "failed", "Analysis failed"
            current.agent_statuses = {key: ("failed" if value == "running" else value)
                                      for key, value in (current.agent_statuses or {}).items()}
            # Keep upstream/connection details out of API responses and user-visible records.
            current.errors = (current.errors or []) + [{"message": f"Analysis failed ({type(exc).__name__}). Check the backend log."}]
            current.completed_at = datetime.now(timezone.utc)
            db.commit()
    finally:
        db.close()


@app.get("/api/health")
def health():
    return {"status": "ok", "service": settings.app_name}


@app.post("/api/auth/register", response_model=TokenResponse, status_code=201)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.lower()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(409, "An account with this email already exists")
    user = User(name=payload.name.strip(), email=email, password_hash=hash_password(payload.password))
    db.add(user); db.commit(); db.refresh(user)
    return {"access_token": create_access_token(user.id), "user": {"id": user.id, "name": user.name, "email": user.email}}


@app.post("/api/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(401, "Email or password is incorrect")
    return {"access_token": create_access_token(user.id), "user": {"id": user.id, "name": user.name, "email": user.email}}


@app.get("/api/auth/me")
def me(user: User = Depends(current_user)):
    return {"id": user.id, "name": user.name, "email": user.email}


@app.get("/api/startups", response_model=list[StartupRead])
def list_startups(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return db.query(Startup).filter(Startup.user_id == user.id).order_by(Startup.created_at.desc()).all()


@app.post("/api/startups", response_model=StartupRead, status_code=201)
def create_startup(payload: StartupCreate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    startup = Startup(**payload.model_dump(), user_id=user.id)
    db.add(startup); db.commit(); db.refresh(startup)
    return startup


@app.get("/api/startups/{startup_id}", response_model=StartupRead)
def get_startup(startup_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return owned_startup(db, startup_id, user.id)


@app.put("/api/startups/{startup_id}", response_model=StartupRead)
def update_startup(startup_id: int, payload: StartupCreate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    startup = owned_startup(db, startup_id, user.id)
    for key, value in payload.model_dump().items():
        setattr(startup, key, value)
    db.commit(); db.refresh(startup)
    return startup


@app.delete("/api/startups/{startup_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_startup(startup_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    startup = owned_startup(db, startup_id, user.id)
    db.delete(startup); db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.post("/api/startups/{startup_id}/analyze", response_model=AnalysisRead, status_code=202)
def start_analysis(startup_id: int, tasks: BackgroundTasks, user: User = Depends(current_user), db: Session = Depends(get_db)):
    startup = owned_startup(db, startup_id, user.id)
    analysis = Analysis(startup_id=startup.id, status="queued", progress=0)
    db.add(analysis); db.commit(); db.refresh(analysis)
    data = {"startup_name": startup.startup_name, "description": startup.description, "country": startup.country,
            "industry": startup.industry, "target_audience": startup.target_audience, "budget": startup.budget,
            "currency": startup.currency, "business_stage": startup.business_stage}
    data["preferred_business_model"] = startup.preferred_business_model
    data["additional_information"] = startup.additional_information
    tasks.add_task(execute_analysis, analysis.id, data)
    return analysis


@app.get("/api/analysis/{analysis_id}", response_model=AnalysisRead)
def get_analysis(analysis_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return owned_analysis(db, analysis_id, user.id)


@app.get("/api/analysis/{analysis_id}/status")
def analysis_status(analysis_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    analysis = owned_analysis(db, analysis_id, user.id)
    return {"id": analysis.id, "status": analysis.status, "progress": analysis.progress,
            "current_task": analysis.current_task, "errors": analysis.errors}


@app.get("/api/analysis/{analysis_id}/agents")
def get_analysis_agents(analysis_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    analysis = owned_analysis(db, analysis_id, user.id)
    saved = {row.agent_name: row for row in analysis.agent_outputs}
    agents = [
        ("idea_analyst", "Idea Analyst", "Structures the problem, solution, customer, and assumptions", 15),
        ("market_researcher", "Market Researcher", "Finds market evidence, competitors, and trends", 42),
        ("customer_intelligence", "Customer Intelligence", "Builds customer hypotheses and validation questions", 42),
        ("financial_analyst", "Financial Analyst", "Estimates costs and pricing in your selected currency", 67),
        ("strategy_critic", "Strategy & Critic", "Checks evidence, risks, and the final decision", 84),
    ]
    return [{"key": key, "name": name, "description": description,
             "status": analysis.agent_statuses.get(key, "queued"),
             "output": saved[key].output if key in saved else None}
            for key, name, description, threshold in agents]


@app.get("/api/analyses", response_model=list[AnalysisRead])
def list_analyses(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return (db.query(Analysis).join(Startup).filter(Startup.user_id == user.id)
            .order_by(Analysis.created_at.desc()).limit(100).all())


@app.get("/api/analysis/{analysis_id}/events")
async def analysis_events(analysis_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    owned_analysis(db, analysis_id, user.id)
    async def stream():
        last = None
        for _ in range(300):
            with SessionLocal() as session:
                item = session.get(Analysis, analysis_id)
                if not item:
                    break
                data = {"id": item.id, "status": item.status, "progress": item.progress, "current_task": item.current_task}
            encoded = json.dumps(data)
            if encoded != last:
                yield f"data: {encoded}\n\n"
                last = encoded
            if data["status"] in ("completed", "failed", "cancelled"):
                break
            await asyncio.sleep(2)
    return StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.get("/api/analysis/{analysis_id}/report")
def get_report(analysis_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    analysis = owned_analysis(db, analysis_id, user.id)
    if analysis.status != "completed":
        raise HTTPException(409, "Report is not ready yet")
    return analysis.results


@app.get("/api/reports")
def list_reports(user: User = Depends(current_user), db: Session = Depends(get_db)):
    records = (db.query(Report).join(Analysis).join(Startup).filter(Startup.user_id == user.id)
               .order_by(Report.created_at.desc()).limit(100).all())
    return [{"id": row.id, "analysis_id": row.analysis_id, "startup_name": row.analysis.startup.startup_name,
             "decision": row.content.get("feasibility_decision", "REVISE"), "created_at": row.created_at}
            for row in records]


@app.get("/api/reports/{report_id}")
def get_saved_report(report_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    report = (db.query(Report).join(Analysis).join(Startup)
              .filter(Report.id == report_id, Startup.user_id == user.id).first())
    if not report:
        raise HTTPException(404, "Report not found")
    return report.content


@app.post("/api/analysis/{analysis_id}/feedback", status_code=201)
def feedback(analysis_id: int, payload: dict, user: User = Depends(current_user), db: Session = Depends(get_db)):
    owned_analysis(db, analysis_id, user.id)
    message = str(payload.get("feedback", "")).strip()
    if not message or len(message) > 5000:
        raise HTTPException(422, "Feedback must contain 1–5000 characters")
    item = Feedback(analysis_id=analysis_id, user_id=user.id, feedback=message)
    db.add(item); db.commit()
    return {"status": "received"}


@app.post("/api/analysis/{analysis_id}/cancel")
def cancel_analysis(analysis_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    analysis = owned_analysis(db, analysis_id, user.id)
    if analysis.status in ("queued", "running"):
        analysis.status, analysis.current_task = "cancelled", "Cancelled by user"
        analysis.completed_at = datetime.now(timezone.utc)
        db.commit()
    return {"status": analysis.status}


@app.get("/api/analysis/{analysis_id}/export")
def export_report(analysis_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    analysis = owned_analysis(db, analysis_id, user.id)
    if analysis.status != "completed":
        raise HTTPException(409, "Report is not ready yet")
    pdf_bytes = render_report_pdf(analysis.startup.startup_name, analysis.results, analysis_id)
    return Response(pdf_bytes, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="venturemind-report-{analysis_id}.pdf"'})
