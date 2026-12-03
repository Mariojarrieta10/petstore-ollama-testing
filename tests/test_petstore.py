"""5 pruebas de API sobre Petstore (Swagger): crear, consultar, buscar, actualizar y borrar."""

import time

from conftest import new_pet

MAX_RESPONSE_SECONDS = 3.0


def test_create_pet(client):
    """POST /pet crea la mascota y devuelve el mismo cuerpo."""
    pet = new_pet()
    r = client.post("/pet", json=pet)
    try:
        assert r.status_code == 200, f"HTTP {r.status_code}: {r.text[:200]}"
        body = r.json()
        assert body["id"] == pet["id"]
        assert body["name"] == pet["name"]
        assert body["status"] == "available"
    finally:
        client.delete(f"/pet/{pet['id']}")


def test_get_pet_by_id(client, created_pet):
    """GET /pet/{id} devuelve la mascota creada, con JSON válido y en menos de 3 s."""
    start = time.perf_counter()
    r = client.get(f"/pet/{created_pet['id']}")
    elapsed = time.perf_counter() - start
    assert r.status_code == 200, f"HTTP {r.status_code}: {r.text[:200]}"
    assert r.headers.get("content-type", "").startswith("application/json")
    assert r.json()["name"] == created_pet["name"]
    assert elapsed < MAX_RESPONSE_SECONDS, f"Respuesta lenta: {elapsed:.2f}s"


def test_find_pets_by_status(client):
    """GET /pet/findByStatus devuelve una lista y todas tienen el estado pedido."""
    r = client.get("/pet/findByStatus", params={"status": "available"})
    assert r.status_code == 200, f"HTTP {r.status_code}: {r.text[:200]}"
    pets = r.json()
    assert isinstance(pets, list)
    wrong = [p.get("id") for p in pets if p.get("status") != "available"]
    assert not wrong, f"Mascotas con estado distinto a 'available': {wrong[:5]}"


def test_update_pet(client, created_pet):
    """PUT /pet cambia nombre y estado, y el GET posterior lo refleja."""
    updated = {**created_pet, "name": created_pet["name"] + "-upd", "status": "sold"}
    r = client.put("/pet", json=updated)
    assert r.status_code == 200, f"HTTP {r.status_code}: {r.text[:200]}"
    got = client.get(f"/pet/{created_pet['id']}").json()
    assert got["name"] == updated["name"]
    assert got["status"] == "sold"


def test_delete_pet_then_404(client):
    """DELETE /pet/{id} borra la mascota y luego GET responde 404."""
    pet = new_pet()
    assert client.post("/pet", json=pet).status_code == 200
    r = client.delete(f"/pet/{pet['id']}")
    assert r.status_code == 200, f"HTTP {r.status_code}: {r.text[:200]}"
    assert client.get(f"/pet/{pet['id']}").status_code == 404
