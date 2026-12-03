"""Dashboard local (Streamlit): corre las pruebas vía la API FastAPI y muestra resultados, tendencia y análisis de Ollama."""

import os

import altair as alt
import httpx
import pandas as pd
import streamlit as st

API_URL = os.getenv("API_URL", "http://localhost:8000").rstrip("/")
BASES = {
    "Petstore v3 (petstore3.swagger.io)": "https://petstore3.swagger.io/api/v3",
    "Petstore v2 (petstore.swagger.io)": "https://petstore.swagger.io/v2",
}
SERIES = "#257de0"  # un solo color de serie: las gráficas tienen una sola serie
STATUS = {  # estado: siempre ícono + texto, nunca solo color
    "passed": ("✅", "Pasó"),
    "failed": ("❌", "Falló"),
    "error": ("⚠️", "Error de preparación"),
    "skipped": ("⏭️", "Omitida"),
}

st.set_page_config(page_title="Petstore API Testing + Ollama", page_icon="🧪", layout="wide")


def api(method: str, path: str, **kw):
    r = httpx.request(method, f"{API_URL}{path}", timeout=600, **kw)
    r.raise_for_status()
    return r.json()


# ── Barra lateral: conexión y ejecución ──
with st.sidebar:
    st.header("Ejecución")
    try:
        health = api("GET", "/health")
        o = health["ollama"]
        if o["ok"] and o["model_ready"]:
            st.success(f"Ollama listo · {o['model']}")
        elif o["ok"]:
            st.warning(f"Ollama corre, pero falta el modelo: `ollama pull {o['model']}`")
        else:
            st.error("Ollama no responde: abre Ollama.app o corre `ollama serve`")
    except Exception:  # noqa: BLE001
        st.error(f"La API no responde en {API_URL}. Arráncala con `./run.sh api`.")
        st.stop()

    base_label = st.selectbox("API a probar", list(BASES))
    use_ai = st.toggle("Analizar con Ollama", value=True)
    if st.button("▶ Correr las 5 pruebas", type="primary", width="stretch"):
        with st.spinner("Corriendo pytest" + (" y analizando con Ollama…" if use_ai else "…")):
            run = api("POST", "/runs", json={"base_url": BASES[base_label], "analyze": use_ai})
        st.session_state["run_id"] = run["id"]

runs = api("GET", "/runs")
st.title("🧪 Petstore API Testing + Ollama")
if not runs:
    st.info("Todavía no hay corridas. Usa **▶ Correr las 5 pruebas** en la barra lateral.")
    st.stop()

ids = [r["id"] for r in runs]
sel = st.session_state.get("run_id", ids[0])
run_id = st.selectbox("Corrida", ids, index=ids.index(sel) if sel in ids else 0,
                      format_func=lambda i: next(f"{r['created_at']} · {r['base_url']}" for r in runs if r["id"] == i))
run = next(r for r in runs if r["id"] == run_id)
s = run["summary"]

# ── KPIs: números sueltos, no gráficas ──
rate = (s["passed"] / s["total"] * 100) if s["total"] else 0
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Pruebas", s["total"])
c2.metric("✅ Pasaron", s["passed"])
c3.metric("❌ Fallaron", s["failed"])
c4.metric("⚠️ Errores", s["error"])
c5.metric("Tasa de éxito", f"{rate:.0f}%")
st.caption(f"API probada: `{run['base_url']}` · duración total {run['duration_s']} s")

# ── Detalle por prueba ──
left, right = st.columns([3, 2])
tests = pd.DataFrame(run["tests"])
tests["Estado"] = tests["outcome"].map(lambda o: " ".join(STATUS.get(o, ("•", o))))
with left:
    st.subheader("Resultado por prueba")
    st.dataframe(
        tests[["name", "Estado", "duration_s", "error"]].rename(
            columns={"name": "Prueba", "duration_s": "Duración (s)", "error": "Error"}),
        hide_index=True, width="stretch",
    )
with right:
    st.subheader("Duración por prueba (s)")
    bars = (
        alt.Chart(tests)
        .mark_bar(color=SERIES, cornerRadiusEnd=4, size=14)
        .encode(
            x=alt.X("duration_s:Q", title="segundos", axis=alt.Axis(grid=True, gridOpacity=0.3)),
            y=alt.Y("name:N", title=None, sort="-x"),
            tooltip=[alt.Tooltip("name:N", title="Prueba"), alt.Tooltip("Estado:N"),
                     alt.Tooltip("duration_s:Q", title="Duración (s)", format=".2f")],
        )
        .properties(height=220)
    )
    st.altair_chart(bars, width="stretch")

# ── Análisis de Ollama ──
st.subheader("🤖 Análisis de Ollama")
if run.get("analysis"):
    st.markdown(run["analysis"])
else:
    st.caption("Esta corrida no tiene análisis.")
if st.button("Analizar / re-analizar esta corrida"):
    with st.spinner("Ollama analizando…"):
        api("POST", f"/runs/{run_id}/analyze")
    st.session_state["run_id"] = run_id
    st.rerun()

# ── Tendencia ──
if len(runs) > 1:
    st.subheader("Tasa de éxito por corrida (%)")
    hist = pd.DataFrame([{
        "Corrida": r["created_at"],
        "Tasa de éxito (%)": round(r["summary"]["passed"] / r["summary"]["total"] * 100, 1) if r["summary"]["total"] else 0,
        "API": r["base_url"],
    } for r in reversed(runs)])
    hover = alt.selection_point(fields=["Corrida"], nearest=True, on="pointerover", empty=False)
    base = alt.Chart(hist).encode(x=alt.X("Corrida:N", title=None, sort=None, axis=alt.Axis(labelAngle=-30)))
    line = base.mark_line(color=SERIES, strokeWidth=2)
    pts = base.mark_point(color=SERIES, filled=True, size=70).encode(
        y=alt.Y("Tasa de éxito (%):Q", scale=alt.Scale(domain=[0, 100]), axis=alt.Axis(gridOpacity=0.3)),
        tooltip=["Corrida:N", "Tasa de éxito (%):Q", "API:N"],
    ).add_params(hover)
    rule = base.mark_rule(color="#666666").encode(opacity=alt.condition(hover, alt.value(0.6), alt.value(0)))
    st.altair_chart((line.encode(y="Tasa de éxito (%):Q") + pts + rule).properties(height=260), width="stretch")
    with st.expander("Ver tabla de corridas"):
        st.dataframe(hist, hide_index=True, width="stretch")
