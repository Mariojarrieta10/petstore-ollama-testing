"""Análisis de una corrida con Ollama (REST API local) usando Qwen 2.5 3B."""

from __future__ import annotations

import json
import os

import httpx

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434").rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")

SYSTEM = (
    "Eres un ingeniero de QA experto en pruebas de APIs REST. Analizas resultados de pytest contra la API "
    "Petstore de Swagger. Responde en español, claro y breve, en Markdown con estas secciones: "
    "## Resumen, ## Fallos y causa probable, ## ¿Es la API o es la prueba?, ## Recomendaciones. "
    "No inventes datos que no estén en el resultado."
)


def status() -> dict:
    """Si Ollama responde y si el modelo está descargado."""
    try:
        r = httpx.get(f"{OLLAMA_URL}/api/tags", timeout=5)
        models = [m["name"] for m in r.json().get("models", [])]
        return {"ok": True, "model": OLLAMA_MODEL, "model_ready": OLLAMA_MODEL in models, "models": models}
    except Exception as exc:  # noqa: BLE001 — el dashboard solo necesita saber que no hay Ollama
        return {"ok": False, "model": OLLAMA_MODEL, "model_ready": False, "error": str(exc)}


def analyze(run: dict) -> str:
    """Le pasa el resumen de la corrida al modelo y devuelve su análisis en Markdown."""
    payload = {
        "base_url": run["base_url"],
        "summary": run["summary"],
        "duration_s": run["duration_s"],
        "tests": [{**t, "error": t["error"][:500]} for t in run["tests"]],
    }
    r = httpx.post(
        f"{OLLAMA_URL}/api/chat",
        json={
            "model": OLLAMA_MODEL,
            "stream": False,
            "options": {"temperature": 0.2},
            "messages": [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": "Resultado de la corrida:\n```json\n" + json.dumps(payload, ensure_ascii=False, indent=1) + "\n```"},
            ],
        },
        timeout=300,
    )
    r.raise_for_status()
    return r.json()["message"]["content"].strip()
