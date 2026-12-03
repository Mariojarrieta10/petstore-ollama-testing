"""Fixtures compartidas: cliente HTTPX contra la API de Petstore y una mascota de prueba que se limpia sola."""

import os
import random

import httpx
import pytest

# Petstore v3 por defecto. La v2 (https://petstore.swagger.io/v2) usa las mismas rutas de /pet y /store.
BASE_URL = os.getenv("PETSTORE_BASE_URL", "https://petstore3.swagger.io/api/v3").rstrip("/")
TIMEOUT = float(os.getenv("PETSTORE_TIMEOUT", "15"))


@pytest.fixture(scope="session")
def client():
    with httpx.Client(base_url=BASE_URL, timeout=TIMEOUT, headers={"Accept": "application/json"}) as c:
        yield c


def new_pet(status: str = "available") -> dict:
    """Mascota con id alto y aleatorio: la API es pública y compartida, así no pisamos datos de otros."""
    pet_id = random.randint(9_000_000_000, 9_999_999_999)
    return {
        "id": pet_id,
        "name": f"qa-pet-{pet_id}",
        "category": {"id": 1, "name": "Dogs"},
        "photoUrls": ["https://example.com/qa.png"],
        "tags": [{"id": 1, "name": "qa-ollama"}],
        "status": status,
    }


@pytest.fixture
def created_pet(client):
    """Crea una mascota, la entrega al test y la borra al final (si sigue existiendo)."""
    pet = new_pet()
    r = client.post("/pet", json=pet)
    assert r.status_code == 200, f"No se pudo crear la mascota de prueba: HTTP {r.status_code} {r.text[:200]}"
    yield r.json()
    client.delete(f"/pet/{pet['id']}")
