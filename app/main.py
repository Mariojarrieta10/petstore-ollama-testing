"""API local: corre las pruebas, guarda el historial y pide el análisis a Ollama."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from app import ai, runner

app = FastAPI(title="Petstore API Testing + Ollama", version="1.0.0")


class RunRequest(BaseModel):
    base_url: str = runner.DEFAULT_BASE_URL
    analyze: bool = True


@app.get("/health")
def health():
    return {"api": "ok", "ollama": ai.status()}


@app.post("/runs")
def create_run(req: RunRequest):
    """Corre las 5 pruebas; si analyze=true, Ollama analiza el resultado."""
    run = runner.run_tests(req.base_url)
    if req.analyze:
        run = _analyze(run)
    return run


@app.get("/runs")
def list_runs():
    return runner.history()


@app.get("/runs/{run_id}")
def get_run(run_id: str):
    run = runner.load(run_id)
    if run is None:
        raise HTTPException(404, "Corrida no encontrada")
    return run


@app.post("/runs/{run_id}/analyze")
def analyze_run(run_id: str):
    run = runner.load(run_id)
    if run is None:
        raise HTTPException(404, "Corrida no encontrada")
    return _analyze(run)


def _analyze(run: dict) -> dict:
    try:
        run["analysis"] = ai.analyze(run)
    except Exception as exc:  # noqa: BLE001 — la corrida vale aunque Ollama falle
        run["analysis"] = f"⚠️ No se pudo analizar con Ollama ({ai.OLLAMA_MODEL}): {exc}"
    runner.save(run)
    return run
