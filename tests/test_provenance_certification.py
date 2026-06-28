import pytest
import db
import provenance_certification

@pytest.fixture
def tmp_db(tmp_path, monkeypatch):
    db_path = str(tmp_path / "test.db")
    monkeypatch.setenv("DB_PATH", db_path)
    import importlib
    importlib.reload(db)
    db.init_db()
    yield db_path

def test_valid_user_gets_certified(tmp_db):
    result = provenance_certification.verify_and_certify(
        user_id="U001", name="Alice Chen", dob="1985-03-12",
        address="123 Main St, Portland OR", ssn="123-45-6789"
    )
    assert result["success"] is True
    assert "certificate_id" in result
    assert result["status"] == "Active"

def test_invalid_user_fails(tmp_db):
    result = provenance_certification.verify_and_certify(
        user_id="U001", name="Wrong Name", dob="1985-03-12",
        address="123 Main St, Portland OR", ssn="123-45-6789"
    )
    assert result["success"] is False

def test_duplicate_certification(tmp_db):
    provenance_certification.verify_and_certify(
        user_id="U002", name="Bob Martinez", dob="1990-07-22",
        address="456 Oak Ave, Austin TX", ssn="234-56-7890"
    )
    result = provenance_certification.verify_and_certify(
        user_id="U002", name="Bob Martinez", dob="1990-07-22",
        address="456 Oak Ave, Austin TX", ssn="234-56-7890"
    )
    assert result["success"] is True
    assert "Already certified" in result["message"]
