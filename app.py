import uuid
import json
from datetime import datetime, timezone
from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv

import db
import guardrail
import transparency
import audit
import appeals
import provenance_certification
from rate_limiter import limiter

load_dotenv()

app = Flask(__name__)
CORS(app)
#app.json.sort_keys = False
limiter.init_app(app)

db.init_db()

MOCK_USERS = {u["id"]: u for u in provenance_certification.MOCK_USERS}

@app.route("/login", methods=["POST"])
def login():
    data = request.get_json()
    creator_id = data.get("creator_id")
    if not creator_id or creator_id not in MOCK_USERS:
        return jsonify({"error": "Invalid creator_id"}), 401
    return jsonify({"creator_id": creator_id, "name": MOCK_USERS[creator_id]["name"], "message": "Login successful"}),201

@app.route("/post", methods=["POST"])
@limiter.limit("5 per hour; 40 per day; 400 per day",
               key_func=lambda: (request.json or {}).get("creator_id", ""))
async def submit_post():
    data = request.json
    creator_id = data.get("creator_id")
    content = data.get("content")
    if not creator_id or not content:
        return jsonify({"error": "creator_id and content required"}), 400

    conn = db.get_db()
    cert_row = conn.execute("SELECT certificate_id FROM certificates WHERE creator_id = ?", (creator_id,)).fetchone()
    post_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    llm_score = None
    stylometric_score = None
    statistical_score = None
    confidence_score = None
    transp_label = "Verified" if cert_row else None
    decision_details = None
    transp_explanation = None
    certification_id = None if not cert_row else cert_row["certificate_id"]
    if not cert_row:
        result = guardrail.run_and_score(content)
        transp_explanation = transparency.generate_explanation(result["transp_label"], result["decision_details"])
        llm_score = result["llm_score"]
        stylometric_score = result["stylometric_score"]
        statistical_score = result["statistical_score"]
        confidence_score = result["confidence_score"]
        transp_label = result["transp_label"]
        decision_details = result["decision_details"]
    
    conn.execute(
        """INSERT INTO posts (post_id, creator_id, certification_id, created, updated, llm_score, stylometric_score,
           statistical_score, confidence_score, transp_label, decision_details, content)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (post_id, creator_id, certification_id, now, now, llm_score, stylometric_score,
         statistical_score, confidence_score, transp_label,
         decision_details, content)
    )
    conn.commit()
    conn.close()

    await audit.write_log(post_id)
    if not cert_row:
        return jsonify({
            "post_id": post_id,
            "post_content": content,
            "llm_score": llm_score,
            "stylometric_score": stylometric_score,
            "statistical_score": statistical_score,
            "transp_label": transp_label,
            "confidence_score": result["confidence_score"],
            "explanation": transp_explanation,
        }),201
    else:
        return jsonify({
            "post_id": post_id,
            "post_content": content,
            "transp_label": transp_label,
        }),201

@app.route("/posts", methods=["GET"])
def get_user_posts():
    data = request.get_json()
    creator_name = data.get("creator_name") if data else None
    if not creator_name:
        return jsonify({"error": "creator_name required"}), 400

    conn = db.get_db()
    try:
        row = conn.execute(
            "SELECT creator_id FROM creators WHERE creator_name = ?", (creator_name,)
        ).fetchone()

        if row:
            results = conn.execute(
                "SELECT * FROM posts WHERE creator_id = ? ORDER BY created DESC",
                (row["creator_id"],)
            ).fetchall()
            return jsonify([dict(r) for r in results]), 200
        else:
            return jsonify({"error": "Creator not found"}), 404
    finally:
        conn.close()


@app.route("/appeal", methods=["POST"])
async def create_appeal():
    data = request.get_json()
    post_id = data.get("post_id")
    appeal_reason = data.get("appeal_reason")
    if not post_id or not appeal_reason:
        return jsonify({"error": "post_id and appeal_reason required"}), 400
    result = await appeals.create_appeal(post_id, appeal_reason)
    return jsonify(result), 201

@app.route("/appeal", methods=["GET"])
def get_appeals():
    creator_id = request.get_json("creator_id")
    if not creator_id:
        return jsonify({"error": "creator_id required"}), 400
    return jsonify(appeals.get_appeals(creator_id)),200

@app.route("/postLog", methods=["GET"])
def get_log():
    logs = audit.get_recent_logs()
    return jsonify(logs)

@app.route("/prov_certificate", methods=["POST"])
def prov_certificate():
    data = request.get_json()
    result = provenance_certification.verify_and_certify(
        creator_id=data.get("id"),
        name=data.get("name"),
        dob=data.get("dob"),
        address=data.get("address"),
        ssn=data.get("ssn"),
    )
    status = 200 if result["success"] else 400
    return jsonify(result), status

if __name__ == "__main__":
    app.run(debug=True, port = 8000)
