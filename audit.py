import uuid
import json
import asyncio
from datetime import datetime, timezone
from db import get_db

async def write_log(post_id: str) -> dict:
    audit_id = str(uuid.uuid4())
    created = datetime.now(timezone.utc).isoformat()

    def _insert():
        conn = get_db()
        conn.execute(
            "INSERT INTO audit_logs (audit_id, created, post_id) VALUES (?, ?, ?)",
            (audit_id, created, post_id)
        )
        conn.commit()
        conn.close()

    await asyncio.to_thread(_insert)
def get_recent_logs() -> list:
    conn = get_db()
    query = """
        SELECT
            -- Audit info
            al.audit_id,
            al.created AS audit_created,
            
            -- Post info
            p.post_id,
            p.content,
            p.transp_label,
            p.confidence_score,

            -- Appeal info
            ap.appeal_id,
            ap.created AS appeal_created,
            ap.updated AS appeal_updated,
            ap.status AS appeal_status,
            ap.appeal_reason
            
            FROM audit_logs al
            JOIN posts p ON al.post_id = p.post_id
            LEFT JOIN appeals ap ON ap.post_id = p.post_id
            ORDER BY al.created DESC LIMIT 10
        """
    rows = conn.execute(query).fetchall()
    print(len(rows))
    conn.close()
    
    return [{"audit_id": r["audit_id"], "created": r["audit_created"],
            "post_content": r["content"],"post_id": r["post_id"],
            "transp_label": r["transp_label"], "confidence_score": r["confidence_score"],
            "appeal_id": r["appeal_id"],
            "appeal_created":r["appeal_created"],
            "appeal_updated":r["appeal_updated"],
            "appeal_status":r["appeal_status"],
            "appeal_reason":r["appeal_reason"]
            } for r in rows]
