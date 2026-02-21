import pytest
from fastapi.testclient import TestClient
from app import app

client = TestClient(app)


def test_get_models_returns_list():
    response = client.get("/api/models")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) > 0


def test_model_has_required_fields():
    response = client.get("/api/models")
    models = response.json()
    for model in models:
        assert "id" in model
        assert "name" in model
        assert "provider" in model
