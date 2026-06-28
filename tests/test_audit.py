import pytest
import importlib

@pytest.fixture
def client(tmp_path, monkeypatch):
    db_path = str(tmp_path / "test.db")
    monkeypatch.setenv("DB_PATH", db_path)
    import db as db_mod
    importlib.reload(db_mod)
    db_mod.init_db()
    import app as app_mod
    importlib.reload(app_mod)
    app_mod.app.config["TESTING"] = True
    app_mod.limiter.enabled = False
    with app_mod.app.test_client() as c:
        yield c

def test_post_log_creates_entry(client):
    resp = client.post("/postLog", json={"post_id": "p1", "user_id": "u1", "transp_label": "Likely AI"})
    assert resp.status_code == 201
    data = resp.get_json()
    assert "audit_id" in data
    assert "created" in data

def test_get_log_returns_written_entry(client):
    client.post("/postLog", json={"post_id": "p1", "transp_label": "Likely AI", "ensemble_score": 0.8})
    resp = client.get("/postLog")
    assert resp.status_code == 200
    logs = resp.get_json()
    assert len(logs) == 1
    assert logs[0]["audit_data"]["post_id"] == "p1"
    assert logs[0]["audit_data"]["transp_label"] == "Likely AI"

def test_get_log_returns_at_most_10(client):
    for i in range(12):
        client.post("/postLog", json={"post_id": f"p{i}"})
    resp = client.get("/postLog")
    assert resp.status_code == 200
    assert len(resp.get_json()) == 10

def test_get_log_ordered_most_recent_first(client):
    for i in range(3):
        client.post("/postLog", json={"post_id": f"p{i}", "seq": i})
    logs = client.get("/postLog").get_json()
    seqs = [l["audit_data"]["seq"] for l in logs]
    assert seqs == sorted(seqs, reverse=True)

def test_post_log_missing_body_returns_error(client):
    resp = client.post("/postLog", data="", content_type="application/json")
    assert resp.status_code == 400

def test_audit_data_nested_payload_round_trips(client):
    payload = {"post_id": "px", "scores": {"llm": 0.85, "heuristic": 0.7}, "tags": ["ai", "poem"]}
    client.post("/postLog", json=payload)
    logs = client.get("/postLog").get_json()
    assert logs[0]["audit_data"]["scores"]["llm"] == 0.85
    assert logs[0]["audit_data"]["tags"] == ["ai", "poem"]
