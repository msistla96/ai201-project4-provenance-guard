import pytest
import json
from unittest.mock import patch
import db

@pytest.fixture
def app_client(tmp_path, monkeypatch):
    db_path = str(tmp_path / "test.db")
    monkeypatch.setenv("DB_PATH", db_path)
    import importlib
    import db as db_mod
    importlib.reload(db_mod)
    db_mod.init_db()
    import app as app_mod
    importlib.reload(app_mod)
    app_mod.app.config["TESTING"] = True
    app_mod.limiter.enabled = False
    with app_mod.app.test_client() as client:
        yield client

def test_login_valid(app_client):
    resp = app_client.post("/login", json={"user_id": "U001"})
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["user_id"] == "U001"

def test_login_invalid(app_client):
    resp = app_client.post("/login", json={"user_id": "BAD"})
    assert resp.status_code == 401

MOCK_GUARDRAIL = {
    "llm_score": 0.85, "heuristics_score": 0.75, "signal3_score": 0.8,
    "ensemble_score": 0.8, "transp_label": "Likely AI",
    "decision_details": "Test details",
    "llm_result": {"source": "LLM", "label": "Likely AI", "confidence_score": 0.85, "decision_details": "Test"},
    "heuristic_result": {"source": "stylometric", "confidence_score": 0.75, "decision_details": "Test"},
}

@patch("app.transparency.generate_explanation", return_value="Your post was flagged as AI.")
@patch("app.guardrail.run", return_value=MOCK_GUARDRAIL)
def test_submit_post(mock_run, mock_transp, app_client):
    resp = app_client.post("/post", json={"user_id": "U001", "content": "Hello world"})
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["transp_label"] == "Likely AI"
    assert "post_id" in data

@patch("app.transparency.generate_explanation", return_value="Explanation")
@patch("app.guardrail.run", return_value=MOCK_GUARDRAIL)
def test_submit_post_missing_fields(mock_run, mock_transp, app_client):
    resp = app_client.post("/post", json={"user_id": "U001"})
    assert resp.status_code == 400

@patch("app.transparency.generate_explanation", return_value="Explanation")
@patch("app.guardrail.run", return_value=MOCK_GUARDRAIL)
def test_get_user_posts(mock_run, mock_transp, app_client):
    app_client.post("/post", json={"user_id": "U001", "content": "Hello"})
    resp = app_client.get("/user/posts?user_id=U001")
    assert resp.status_code == 200
    assert len(resp.get_json()) == 1

def test_create_appeal(app_client):
    resp = app_client.post("/appeal", json={"post_id": "p1", "user_id": "U001"})
    assert resp.status_code == 201

def test_get_appeals(app_client):
    app_client.post("/appeal", json={"post_id": "p1", "user_id": "U001"})
    resp = app_client.get("/appeals?user_id=U001")
    assert resp.status_code == 200
    assert len(resp.get_json()) == 1

def test_post_log(app_client):
    resp = app_client.post("/postLog", json={"post_id": "p1", "transp_label": "Likely AI"})
    assert resp.status_code == 201

def test_get_log(app_client):
    app_client.post("/postLog", json={"post_id": "p1"})
    resp = app_client.get("/postLog")
    assert resp.status_code == 200
    assert len(resp.get_json()) == 1

def test_prov_certificate_valid(app_client):
    resp = app_client.post("/prov_certificate", json={
        "user_id": "U001", "name": "Alice Chen", "dob": "1985-03-12",
        "address": "123 Main St, Portland OR", "ssn": "123-45-6789"
    })
    assert resp.status_code == 200
    assert resp.get_json()["success"] is True

def test_prov_certificate_invalid(app_client):
    resp = app_client.post("/prov_certificate", json={
        "user_id": "U001", "name": "Wrong", "dob": "1985-03-12",
        "address": "123 Main St, Portland OR", "ssn": "123-45-6789"
    })
    assert resp.status_code == 400
