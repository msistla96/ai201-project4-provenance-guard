import sqlite3
import os

DB_PATH = os.environ.get("DB_PATH", "provenance.db")
MOCK_USERS = [
    {"id": "U001", "name": "Alice Chen", "dob": "1985-03-12", "ssn": "123-45-6789", "age": 41},
    {"id": "U002", "name": "Bob Martinez", "dob": "1990-07-22", "ssn": "234-56-7890", "age": 35},
    {"id": "U003", "name": "Chloe Kim", "dob": "1978-11-05", "ssn": "345-67-8901", "age": 47},
    {"id": "U004", "name": "Priyanka Adepalli", "dob": "1995-01-30", "ssn": "456-78-9012", "age": 31},
]

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()
    c.executescript("""
        CREATE TABLE IF NOT EXISTS creators (
            creator_id TEXT PRIMARY KEY,
            creator_name TEXT,
            creator_age INTEGER,
            creator_dob TEXT,
            creator_ssn TEXT,
            creator_certified INTEGER DEFAULT 0,
            creator_certification_id TEXT
        );

        CREATE TABLE IF NOT EXISTS certificates (
            certificate_id TEXT PRIMARY KEY,
            creator_id TEXT NOT NULL,
            created TEXT,
            updated TEXT,
            status TEXT,
            FOREIGN KEY (creator_id) REFERENCES creators(creator_id)
        );

        CREATE TABLE IF NOT EXISTS posts (
            post_id TEXT PRIMARY KEY,
            creator_id TEXT NOT NULL,
            certification_id TEXT,
            created TEXT,
            updated TEXT,
            llm_score REAL,
            stylometric_score REAL,
            statistical_score REAL,
            confidence_score REAL,
            transp_label TEXT,
            decision_details TEXT,
            content TEXT,
            FOREIGN KEY (creator_id) REFERENCES creators(creator_id),
            FOREIGN KEY (certification_id) REFERENCES certificates(certificate_id)
        );

        CREATE TABLE IF NOT EXISTS appeals (
            appeal_id TEXT PRIMARY KEY,
            post_id TEXT NOT NULL,
            appeal_author_id TEXT NOT NULL,
            created TEXT,
            updated TEXT,
            status TEXT,
            appeal_reason TEXT,
            FOREIGN KEY (post_id) REFERENCES posts(post_id),
            FOREIGN KEY (appeal_author_id) REFERENCES creators(creator_id)
        );

        CREATE TABLE IF NOT EXISTS audit_logs (
            audit_id TEXT PRIMARY KEY,
            created TEXT,
            post_id TEXT,
            FOREIGN KEY (post_id) REFERENCES posts(post_id)
        );
    """)
    conn.commit()
    for user in MOCK_USERS:
        conn.execute(
            "INSERT OR IGNORE INTO creators (creator_id, creator_name, creator_age, creator_dob, creator_ssn) VALUES (?, ?, ?, ?, ?)",
            (user["id"], user["name"],user["age"], user["dob"], user["ssn"])
        )

    conn.commit()
    conn.close()
    print("Done")
    conn.close()
