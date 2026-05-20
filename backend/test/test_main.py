import os
import sys
import pytest

# Fix path — add backend/ to sys.path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_register_user():
    response = client.post("/auth/register", json={
        "username": "testuser_xyz",
        "password": "testpass123"
    })
    assert response.status_code in (201, 400)


def test_login_wrong_password():
    response = client.post("/auth/login", json={
        "username": "testuser_xyz",
        "password": "wrongpassword"
    })
    assert response.status_code == 401


def test_preview_empty_text():
    response = client.post("/presentation/preview", json={"text": ""})
    assert response.status_code == 400


def test_export_invalid_template():
    response = client.post("/presentation/export", json={
        "slides": [{"title": "Test", "bullets": ["Point 1"]}],
        "template": "nonexistent"
    })
    assert response.status_code == 400


def test_projects_without_auth():
    response = client.get("/projects/")
    assert response.status_code in (401, 403)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])