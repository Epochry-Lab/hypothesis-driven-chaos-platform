from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from prometheus_client import make_asgi_app

from chaos_platform.controller import ChaosController
from chaos_platform.models import ExperimentSpec

app = FastAPI(title="Hypothesis-Driven Chaos Platform", version="1.0.0")
app.mount("/metrics", make_asgi_app())
controller = ChaosController()


@app.get("/health")
def health():
    return {"status": "healthy", "experiments": len(controller.store.list())}


@app.get("/api/experiments")
def list_experiments():
    return controller.store.list()


@app.get("/api/experiments/{experiment_id}")
def get_experiment(experiment_id: str):
    record = controller.store.get(experiment_id)
    if not record:
        raise HTTPException(status_code=404, detail="experiment not found")
    return record


@app.post("/api/experiments", status_code=202)
def start_experiment(spec: ExperimentSpec):
    return controller.start(spec)


@app.post("/api/experiments/{experiment_id}/abort")
def abort_experiment(experiment_id: str):
    record = controller.abort(experiment_id)
    if not record:
        raise HTTPException(status_code=404, detail="experiment not found")
    return record


@app.get("/", response_class=HTMLResponse)
def dashboard():
    return Path(__file__).with_name("dashboard.html").read_text(encoding="utf-8")

