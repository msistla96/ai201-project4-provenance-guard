import pytest
import asyncio
import importlib
from datetime import datetime, timezone
import db

@pytest.fixture
def tmp_db(tmp_path, monkeypatch):
    db_path = str(tmp_path / "test.db")
    monkeypatch.setenv("DB_PATH", db_path)
    importlib.reload(db)
    db.init_db()
    yield db_path

def insert_post(post_id, creator_id="user-1"):
    conn = db.get_db()
    now = datetime.now(timezone.utc).isoformat()
    conn.execute(
        "INSERT INTO creators (creator_id, creator_name) VALUES (?, ?) ON CONFLICT DO NOTHING",
        (creator_id, creator_id)
    )
    conn.execute(
        """INSERT INTO posts (post_id, creator_id, created, updated, transp_label, content)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (post_id, creator_id, now, now, "Likely AI", "test content")
    )
    conn.commit()
    conn.close()

def test_write_log_inserts_entry(tmp_db):
    import audit
    insert_post("p1")
    asyncio.run(audit.write_log("p1"))
    conn = db.get_db()
    row = conn.execute("SELECT * FROM audit_logs WHERE post_id = ?", ("p1",)).fetchone()
    conn.close()
    assert row is not None
    assert row["post_id"] == "p1"
    assert row["audit_id"] is not None

def test_get_recent_logs_returns_entries(tmp_db):
    import audit
    insert_post("p1")
    asyncio.run(audit.write_log("p1"))
    logs = audit.get_recent_logs()
    assert len(logs) == 1
    assert logs[0]["audit_id"] is not None

def test_get_recent_logs_returns_at_most_10(tmp_db):
    import audit
    for i in range(12):
        insert_post(f"p{i}", f"user-{i}")
        asyncio.run(audit.write_log(f"p{i}"))
    logs = audit.get_recent_logs()
    assert len(logs) == 10

def test_get_recent_logs_ordered_most_recent_first(tmp_db):
    import audit
    for i in range(3):
        insert_post(f"p{i}", f"user-{i}")
        asyncio.run(audit.write_log(f"p{i}"))
    logs = audit.get_recent_logs()
    dates = [l["created"] for l in logs]
    assert dates == sorted(dates, reverse=True)
