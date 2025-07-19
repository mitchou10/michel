from fastapi import FastAPI
from fastapi.testclient import TestClient

from services.rag.api.routes.health import health_router

app = FastAPI()
app.include_router(health_router)

client = TestClient(app)


def test_healthcheck():
    response = client.get("/health")
    assert response.status_code == 200

    data = response.json()

    # Vérifie que les champs de base sont présents
    assert "name" in data
    assert "version" in data
    assert "up_time" in data
    assert "extras" in data
    assert "status" in data
    assert "dependencies" in data

    # Vérifie que les valeurs sont cohérentes
    assert data["status"] == "healthy"
    assert isinstance(data["dependencies"], list)
    assert isinstance(data["extras"], dict)
