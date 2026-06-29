import pytest
import asyncio
import uuid
from datetime import datetime, timezone
from unittest.mock import patch, AsyncMock
import importlib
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

@patch("audit.write_log", new_callable=AsyncMock)
def test_create_appeal(mock_log, tmp_db):
    import appeals
    insert_post("post-123", "user-1")
    result = asyncio.run(appeals.create_appeal("post-123", "I disagree with this decision"))
    assert result["post_id"] == "post-123"
    assert result["status"] == "Under Review"
    assert "appeal_id" in result
    mock_log.assert_awaited_once_with("post-123")

@patch("audit.write_log", new_callable=AsyncMock)
def test_create_appeal_post_not_found(mock_log, tmp_db):
    import appeals
    result = asyncio.run(appeals.create_appeal("nonexistent-post", "reason"))
    assert result[1] == 404

@patch("audit.write_log", new_callable=AsyncMock)
def test_get_appeals_for_user(mock_log, tmp_db):
    import appeals
    insert_post("post-1", "user-1")
    insert_post("post-2", "user-1")
    insert_post("post-3", "user-2")

    asyncio.run(appeals.create_appeal("post-1", "reason A"))
    asyncio.run(appeals.create_appeal("post-2", "reason B"))
    asyncio.run(appeals.create_appeal("post-3", "reason C"))

    user1_appeals = appeals.get_appeals("user-1")
    assert len(user1_appeals) == 2

    user2_appeals = appeals.get_appeals("user-2")
    assert len(user2_appeals) == 1

def test_get_appeals_empty(tmp_db):
    import appeals
    result = appeals.get_appeals("nobody")
    assert result == []
