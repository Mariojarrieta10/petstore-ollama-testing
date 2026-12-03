# Petstore API Testing + Ollama

Pruebas de API contra [Swagger Petstore](https://petstore3.swagger.io/) con pytest, análisis del resultado con un
modelo local (Ollama · Qwen 2.5 3B) y un dashboard local en Streamlit.

| Componente | Tecnología |
|---|---|
| Lenguaje | Python 3.12 |
| Testing | Pytest |
| Reportes | pytest-json-report |
| Backend | FastAPI |
| Comunicación IA | Ollama REST API (`/api/chat`) |
| Modelo | Qwen 2.5 3B (`qwen2.5:3b`) |
| Dashboard | Streamlit (+ Altair) |
| HTTP Client | HTTPX |

## Cómo funciona

```
Streamlit (8501) ──► FastAPI (8000) ──► pytest + pytest-json-report ──► Petstore API
                          │
                          └──► Ollama (11434) · qwen2.5:3b ──► análisis en Markdown
```

1. El dashboard pide `POST /runs` a la API.
2. La API corre pytest con `--json-report`, resume el reporte y lo guarda en `reports/history/<id>.json`.
3. Si se pidió, manda el resumen a Ollama, que devuelve el análisis (resumen, causa probable, si es la API o la
   prueba, y recomendaciones). El análisis queda guardado con la corrida.

## Las 5 pruebas (`tests/test_petstore.py`)

| Prueba | Qué valida |
|---|---|
| `test_create_pet` | `POST /pet` crea la mascota y devuelve el mismo cuerpo |
| `test_get_pet_by_id` | `GET /pet/{id}` devuelve la mascota, JSON válido, en menos de 3 s |
| `test_find_pets_by_status` | `GET /pet/findByStatus` devuelve una lista con el estado pedido |
| `test_update_pet` | `PUT /pet` cambia nombre y estado, y el `GET` lo refleja |
| `test_delete_pet_then_404` | `DELETE /pet/{id}` borra y luego `GET` responde 404 |

Cada prueba usa un id aleatorio alto y limpia lo que crea: la API es pública y compartida.

## Requisitos

- Ollama corriendo (abre Ollama.app o `ollama serve`) con el modelo: `ollama pull qwen2.5:3b`.
- El entorno ya está en `.venv`. Para recrearlo: `python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt`.

## Uso

```bash
./run.sh all          # API (8000) + dashboard (8501) → abre http://localhost:8501
./run.sh api          # solo la API     → docs en http://localhost:8000/docs
./run.sh dashboard    # solo el dashboard (necesita la API arriba)
./run.sh tests        # solo pytest en la terminal
```

En el dashboard: elige la API en la barra lateral, **▶ Correr las 5 pruebas**, y mira KPIs, resultado por prueba,
duración, el análisis de Ollama y la tendencia entre corridas.

## API (FastAPI)

| Método | Ruta | Qué hace |
|---|---|---|
| GET | `/health` | Estado de la API y de Ollama (y si el modelo está descargado) |
| POST | `/runs` | Corre las pruebas. Body: `{"base_url": "...", "analyze": true}` |
| GET | `/runs` | Historial de corridas |
| GET | `/runs/{id}` | Una corrida |
| POST | `/runs/{id}/analyze` | (Re)analiza una corrida con Ollama |

## Configuración (variables de entorno)

| Variable | Por defecto |
|---|---|
| `PETSTORE_BASE_URL` (para `./run.sh tests`) | `https://petstore3.swagger.io/api/v3` |
| `OLLAMA_URL` | `http://localhost:11434` |
| `OLLAMA_MODEL` | `qwen2.5:3b` |
| `API_URL` (dashboard) | `http://localhost:8000` |

## Nota sobre Petstore v3

La API pública v3 a veces responde 500 en todo. En ese caso las pruebas fallan (y Ollama lo detecta como un
problema del servidor). Para comparar, el dashboard permite correr contra la v2 (`https://petstore.swagger.io/v2`),
que usa las mismas rutas.
