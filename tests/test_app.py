import pytest
from unittest.mock import patch, AsyncMock
import importlib
import db as db_mod

MOCK_GUARDRAIL = {
    "llm_score": 0.85,
    "stylometric_score": 0.75,
    "statistical_score": 0.8,
    "confidence_score": 0.8,
    "transp_label": "Likely AI",
    "decision_details": "Test details",
}

@pytest.fixture
def app_client(tmp_path, monkeypatch):
    db_path = str(tmp_path / "test.db")
    monkeypatch.setenv("DB_PATH", db_path)
    importlib.reload(db_mod)
    db_mod.init_db()
    import app as app_mod
    importlib.reload(app_mod)
    app_mod.app.config["TESTING"] = True
    app_mod.limiter.enabled = False
    with app_mod.app.test_client() as client:
        yield client

def test_login_valid(app_client):
    resp = app_client.post("/login", json={"creator_id": "U001"})
    assert resp.status_code == 201
    data = resp.get_json()
    assert data["creator_id"] == "U001"

def test_login_invalid(app_client):
    resp = app_client.post("/login", json={"creator_id": "BAD"})
    assert resp.status_code == 401

@patch("audit.write_log", new_callable=AsyncMock)
@patch("app.transparency.generate_explanation", return_value="Your post was flagged as AI.")
@patch("app.guardrail.run_and_score", return_value=MOCK_GUARDRAIL)
def test_submit_post(mock_run, mock_transp, mock_log, app_client):
    resp = app_client.post("/post", json={"creator_id": "U001", "content": "Hello world"})
    assert resp.status_code == 201
    data = resp.get_json()
    assert data["transp_label"] == "Likely AI"
    assert "post_id" in data

@patch("audit.write_log", new_callable=AsyncMock)
@patch("app.transparency.generate_explanation", return_value="Explanation")
@patch("app.guardrail.run_and_score", return_value=MOCK_GUARDRAIL)
def test_submit_post_missing_fields(mock_run, mock_transp, mock_log, app_client):
    resp = app_client.post("/post", json={"creator_id": "U001"})
    assert resp.status_code == 400

@patch("audit.write_log", new_callable=AsyncMock)
@patch("app.transparency.generate_explanation", return_value="Explanation")
@patch("app.guardrail.run_and_score", return_value=MOCK_GUARDRAIL)
def test_get_user_posts(mock_run, mock_transp, mock_log, app_client):
    app_client.post("/post", json={"creator_id": "U001", "content": "Hello"})
    resp = app_client.get("/posts", json={"creator_name": "Alice Chen"})
    assert resp.status_code == 200
    assert len(resp.get_json()) >= 1

@patch("audit.write_log", new_callable=AsyncMock)
@patch("app.transparency.generate_explanation", return_value="Explanation")
@patch("app.guardrail.run_and_score", return_value=MOCK_GUARDRAIL)
def test_create_appeal_missing_fields(mock_run, mock_transp, mock_log, app_client):
    resp = app_client.post("/appeal", json={"post_id": "p1"})
    assert resp.status_code == 400

def test_get_log(app_client):
    resp = app_client.get("/postLog")
    assert resp.status_code == 200
    assert isinstance(resp.get_json(), list)

def test_prov_certificate_valid(app_client):
    resp = app_client.post("/prov_certificate", json={
        "id": "U001", "name": "Alice Chen", "dob": "1985-03-12",
        "address": "123 Main St, Portland OR", "ssn": "123-45-6789"
    })
    assert resp.status_code == 200
    assert resp.get_json()["success"] is True

def test_prov_certificate_invalid(app_client):
    resp = app_client.post("/prov_certificate", json={
        "id": "U001", "name": "Wrong Name", "dob": "1985-03-12",
        "address": "123 Main St, Portland OR", "ssn": "123-45-6789"
    })
    assert resp.status_code == 400
