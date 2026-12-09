"""
Long-term memory: persists customer-level information across separate conversations.
Backed by SQLite via SQLAlchemy.
"""
from __future__ import annotations

import json
from datetime import datetime
from sqlalchemy import create_engine, text
from src.config import DB_PATH


def _engine():
    return create_engine(f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False})


def init_db() -> None:
    engine = _engine()
    with engine.begin() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS customers (
                customer_id TEXT PRIMARY KEY,
                name TEXT,
                email TEXT,
                profile JSON,
                updated_at TEXT
            )
        """))
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS cases (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_id TEXT UNIQUE,
                customer_id TEXT,
                subject TEXT,
                body TEXT,
                classification JSON,
                resolution TEXT,
                escalation INTEGER DEFAULT 0,
                escalation_reason TEXT,
                confidence REAL,
                evidence JSON,
                analysis TEXT,
                status TEXT DEFAULT 'open',
                created_at TEXT,
                resolved_at TEXT
            )
        """))


def load_customer(customer_id: str) -> dict:
    engine = _engine()
    with engine.connect() as conn:
        row = conn.execute(
            text("SELECT * FROM customers WHERE customer_id = :cid"),
            {"cid": customer_id},
        ).fetchone()
    if not row:
        return {}
    data = dict(row._mapping)
    data["profile"] = json.loads(data["profile"] or "{}")
    return data


def save_customer(customer_id: str, updates: dict) -> None:
    engine = _engine()
    existing = load_customer(customer_id)
    profile = existing.get("profile", {})
    profile.update(updates.get("profile", {}))
    with engine.begin() as conn:
        conn.execute(text("""
            INSERT INTO customers (customer_id, name, email, profile, updated_at)
            VALUES (:cid, :name, :email, :profile, :ts)
            ON CONFLICT(customer_id) DO UPDATE SET
                name = excluded.name,
                email = excluded.email,
                profile = excluded.profile,
                updated_at = excluded.updated_at
        """), {
            "cid": customer_id,
            "name": updates.get("name", existing.get("name", "")),
            "email": updates.get("email", existing.get("email", "")),
            "profile": json.dumps(profile),
            "ts": datetime.utcnow().isoformat(),
        })


def get_customer_cases(customer_id: str, limit: int = 10) -> list[dict]:
    engine = _engine()
    with engine.connect() as conn:
        rows = conn.execute(text("""
            SELECT ticket_id, subject, classification, resolution, status, created_at
            FROM cases
            WHERE customer_id = :cid
            ORDER BY created_at DESC
            LIMIT :lim
        """), {"cid": customer_id, "lim": limit}).fetchall()
    return [dict(r._mapping) for r in rows]


def save_case(case: dict) -> None:
    engine = _engine()
    with engine.begin() as conn:
        conn.execute(text("""
            INSERT INTO cases
                (ticket_id, customer_id, subject, body, classification, resolution,
                 escalation, escalation_reason, confidence, evidence, analysis,
                 status, created_at)
            VALUES
                (:ticket_id, :customer_id, :subject, :body, :classification, :resolution,
                 :escalation, :escalation_reason, :confidence, :evidence, :analysis,
                 :status, :created_at)
            ON CONFLICT(ticket_id) DO UPDATE SET
                classification = excluded.classification,
                resolution = excluded.resolution,
                escalation = excluded.escalation,
                escalation_reason = excluded.escalation_reason,
                confidence = excluded.confidence,
                evidence = excluded.evidence,
                analysis = excluded.analysis,
                status = excluded.status
        """), {
            "ticket_id": case["ticket_id"],
            "customer_id": case.get("customer_id", "unknown"),
            "subject": case.get("subject", ""),
            "body": case.get("body", ""),
            "classification": json.dumps(case.get("classification", {})),
            "resolution": case.get("resolution", ""),
            "escalation": int(case.get("escalation_required", False)),
            "escalation_reason": case.get("escalation_reason", ""),
            "confidence": case.get("confidence", 0.0),
            "evidence": json.dumps(case.get("evidence", [])),
            "analysis": case.get("analysis", ""),
            "status": case.get("status", "open"),
            "created_at": datetime.utcnow().isoformat(),
        })


def update_case_status(ticket_id: str, status: str) -> None:
    engine = _engine()
    with engine.begin() as conn:
        conn.execute(text("""
            UPDATE cases SET status = :status, resolved_at = :ts
            WHERE ticket_id = :tid
        """), {"status": status, "tid": ticket_id, "ts": datetime.utcnow().isoformat()})


def get_case(ticket_id: str) -> dict | None:
    engine = _engine()
    with engine.connect() as conn:
        row = conn.execute(
            text("SELECT * FROM cases WHERE ticket_id = :tid"),
            {"tid": ticket_id},
        ).fetchone()
    if not row:
        return None
    data = dict(row._mapping)
    data["classification"] = json.loads(data.get("classification") or "{}")
    data["evidence"] = json.loads(data.get("evidence") or "[]")
    return data


def get_queue_stats(queue: str | None = None) -> dict:
    engine = _engine()
    with engine.connect() as conn:
        if queue:
            row = conn.execute(text("""
                SELECT COUNT(*) as total,
                       SUM(CASE WHEN status='resolved' THEN 1 ELSE 0 END) as resolved,
                       AVG(confidence) as avg_confidence
                FROM cases
                WHERE JSON_EXTRACT(classification, '$.queue') = :q
            """), {"q": queue}).fetchone()
        else:
            row = conn.execute(text("""
                SELECT COUNT(*) as total,
                       SUM(CASE WHEN status='resolved' THEN 1 ELSE 0 END) as resolved,
                       AVG(confidence) as avg_confidence
                FROM cases
            """)).fetchone()
    return dict(row._mapping) if row else {}
