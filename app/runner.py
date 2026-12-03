"""Corre pytest con pytest-json-report, resume el resultado y lo guarda en el historial."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"
HISTORY = REPORTS / "history"
DEFAULT_BASE_URL = "https://petstore3.swagger.io/api/v3"


def run_tests(base_url: str = DEFAULT_BASE_URL) -> dict:
    """Ejecuta la suite y devuelve el resumen de la corrida (también queda en reports/history/<id>.json)."""
    HISTORY.mkdir(parents=True, exist_ok=True)
    run_id = datetime.now().strftime("%Y%m%d-%H%M%S")
    raw = REPORTS / f"raw-{run_id}.json"
    env = {**os.environ, "PETSTORE_BASE_URL": base_url}
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "--json-report", f"--json-report-file={raw}", "--json-report-omit=log,keywords"],
        cwd=ROOT, env=env, capture_output=True, text=True, timeout=300,
    )
    if not raw.exists():
        raise RuntimeError(f"pytest no generó reporte (código {proc.returncode}): {proc.stdout[-500:]} {proc.stderr[-500:]}")
    run = summarize(json.loads(raw.read_text()), run_id=run_id, base_url=base_url)
    raw.unlink()
    save(run)
    return run


def summarize(report: dict, *, run_id: str, base_url: str) -> dict:
    tests = []
    for t in report.get("tests", []):
        failed_phase = next((p for p in ("setup", "call", "teardown") if t.get(p, {}).get("outcome") == "failed"), None)
        phase = t.get(failed_phase or "call", {})
        error = ""
        if failed_phase:
            crash = phase.get("crash") or {}
            error = crash.get("message") or (phase.get("longrepr") or "")[-600:]
        duration = sum(t.get(p, {}).get("duration", 0) for p in ("setup", "call", "teardown"))
        tests.append({
            "name": t["nodeid"].split("::")[-1],
            "outcome": "error" if failed_phase == "setup" else t["outcome"],
            "duration_s": round(duration, 3),
            "error": error.strip(),
        })
    s = report.get("summary", {})
    return {
        "id": run_id,
        "created_at": datetime.fromtimestamp(report.get("created", datetime.now().timestamp())).isoformat(timespec="seconds"),
        "base_url": base_url,
        "duration_s": round(report.get("duration", 0), 2),
        "summary": {
            "total": s.get("total", len(tests)),
            "passed": s.get("passed", 0),
            "failed": s.get("failed", 0),
            "error": s.get("error", 0),
        },
        "tests": tests,
        "analysis": None,
    }


def save(run: dict) -> None:
    (HISTORY / f"{run['id']}.json").write_text(json.dumps(run, indent=2, ensure_ascii=False))


def load(run_id: str) -> dict | None:
    f = HISTORY / f"{run_id}.json"
    return json.loads(f.read_text()) if f.exists() else None


def history() -> list[dict]:
    """Corridas guardadas, de la más nueva a la más vieja."""
    return [json.loads(f.read_text()) for f in sorted(HISTORY.glob("*.json"), reverse=True)]
