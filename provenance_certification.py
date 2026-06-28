import uuid
from datetime import datetime, timezone
from db import get_db

MOCK_USERS = [
    {"id": "U001", "name": "Alice Chen", "dob": "1985-03-12", "address": "123 Main St, Portland OR", "ssn": "123-45-6789"},
    {"id": "U002", "name": "Bob Martinez", "dob": "1990-07-22", "address": "456 Oak Ave, Austin TX", "ssn": "234-56-7890"},
    {"id": "U003", "name": "Chloe Kim", "dob": "1978-11-05", "address": "789 Pine Rd, Seattle WA", "ssn": "345-67-8901"},
    {"id": "U004", "name": "Priyanka Adepalli", "dob": "1995-01-30", "address": "321 Elm St, Chicago IL", "ssn": "456-78-9012"},
    {"id": "U005", "name": "Eva Rossi", "dob": "1988-09-14", "address": "654 Maple Dr, Boston MA", "ssn": "567-89-0123"},
]

def verify_and_certify(creator_id: str, name: str, dob: str, address: str, ssn: str) -> dict:
    match = None
    for u in MOCK_USERS:
        if u["id"] == creator_id and u["name"] == name and u["dob"] == dob and u["ssn"] == ssn:
            match = u
            break

    if not match:
        return {"success": False, "message": "Identity verification failed. Details do not match records."}

    conn = get_db()
    existing = conn.execute(
        "SELECT * FROM certificates WHERE creator_id = ?", (creator_id,)
    ).fetchone()
    if existing:
        conn.close()
        return {"success": True, "message": "Already certified", "certificate_id": existing["certificate_id"], "status": existing["status"]}

    cert_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    conn.execute(
        "INSERT INTO certificates (certificate_id, creator_id, created, updated, status) VALUES (?, ?, ?, ?, ?)",
        (cert_id, creator_id, now, now, "Active")
    )
    conn.execute(
        "UPDATE creators SET creator_certified = 1, creator_certification_id = ? WHERE creator_id = ?",
        (cert_id, creator_id)
    )
    conn.commit()
    conn.close()
    return {"success": True, "certificate_id": cert_id, "creator_id": creator_id, "created": now, "status": "Active"}
