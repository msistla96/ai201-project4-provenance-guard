import uuid
from datetime import datetime, timezone
from flask import jsonify
from db import get_db
from audit import write_log

async def create_appeal(post_id: str, appeal_reason: str) -> dict:
    appeal_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    conn = get_db()

    creator = conn.execute(
        "SELECT creator_id FROM posts WHERE post_id = ?", (post_id,)
        ).fetchone()

    if not creator:
        return jsonify({"error": "Post not found"}), 404

    conn.execute(
        "INSERT INTO appeals (appeal_id, post_id, appeal_author_id, created, updated, status, appeal_reason) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (appeal_id, post_id, creator["creator_id"], now, now, "Under Review", appeal_reason)
    )
    conn.commit()
    conn.close()

    appeal_data = {
        "appeal_id": appeal_id,
        "post_id": post_id,
        "appeal_author_id": creator["creator_id"],
        "created": now,
        "updated": now,
        "status": "Under Review",
        "appeal_reason": appeal_reason
    }

    await write_log(post_id)
    return appeal_data

def get_appeals(username: str) -> list:
    conn = get_db()
    query = """
        SELECT
            ap.appeal_id,
            ap.post_id,
            ap.created AS appeal_created,
            ap.updated AS appeal_updated,
            ap.status AS appeal_status,
            ap.appeal_reason,
            c.creator_id,
            c.creator_name

        FROM creators c
        JOIN appeals ap ON ap.appeal_author_id = c.creator_id
        WHERE c.creator_name = ?
    """
    rows = conn.execute(query, [username]).fetchall()
    conn.close()
    return [dict(row) for row in rows]
