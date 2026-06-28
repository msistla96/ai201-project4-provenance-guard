import pytest
import db
import appeals

@pytest.fixture
def tmp_db(tmp_path, monkeypatch):
    db_path = str(tmp_path / "test.db")
    monkeypatch.setenv("DB_PATH", db_path)
    import importlib
    importlib.reload(db)
    db.init_db()
    yield db_path

def test_create_appeal(tmp_db):
    result = appeals.create_appeal("post-123", "user-1")
    assert result["post_id"] == "post-123"
    assert result["status"] == "Under Review"
    assert "appeal_id" in result

def test_get_appeals_for_user(tmp_db):
    appeals.create_appeal("post-1", "user-1")
    appeals.create_appeal("post-2", "user-1")
    appeals.create_appeal("post-3", "user-2")

    user1_appeals = appeals.get_appeals("user-1")
    assert len(user1_appeals) == 2

    user2_appeals = appeals.get_appeals("user-2")
    assert len(user2_appeals) == 1

def test_get_appeals_empty(tmp_db):
    result = appeals.get_appeals("nobody")
    assert result == []
