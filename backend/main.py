from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from agents.coordinator import handle_development_request, PipelineError
from analysis.graph_ingest import ingest_codebase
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
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/projects/{project_id}")
def get_project(project_id: str):
    return get_project_graph(project_id)