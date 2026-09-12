from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from agents.coordinator import handle_development_request, PipelineError
from agents.change_impact_agent import analyze_and_explain_impact

from analysis.graph_ingest import ingest_codebase
from analysis.diff_parser import map_diff_to_functions

from graph.neo4j_client import init_driver, close_driver
from graph.reader import get_project_graph


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_driver()
    yield
    close_driver()


app = FastAPI(lifespan=lifespan)


class DevelopRequest(BaseModel):
    user_request: str


class IngestRequest(BaseModel):
    repo_path: str
    project_id: str


class AnalyzeChangeRequest(BaseModel):
    project_id: str
    diff_path: str
    strip_prefix: str = ""


@app.get("/")
def read_root():
    return {"message": "DevAI backend is alive"}


@app.post("/develop")
def develop(request: DevelopRequest):
    try:
        return handle_development_request(request.user_request)
    except PipelineError as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/ingest")
def ingest(request: IngestRequest):
    try:
        return ingest_codebase(
            request.repo_path,
            request.project_id,
        )
    except Exception:
        import traceback
        traceback.print_exc()
        raise


@app.get("/projects/{project_id}")
def get_project(project_id: str):
    return get_project_graph(project_id)


@app.post("/analyze-change")
def analyze_change(request: AnalyzeChangeRequest):
    try:
        with open(request.diff_path, "r", encoding="utf-8") as f:
            diff_text = f.read()

        directly_changed = map_diff_to_functions(
            diff_text,
            request.project_id,
            strip_prefix=request.strip_prefix,
)

        return analyze_and_explain_impact(
            directly_changed,
            request.project_id,
        )

    except Exception:
        import traceback
        traceback.print_exc()
        raise