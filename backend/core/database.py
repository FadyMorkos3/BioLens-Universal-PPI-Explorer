from __future__ import annotations

import json
import os
import sqlite3
import tempfile
import uuid
from pathlib import Path
from typing import Any


def _default_db_path() -> Path:
    configured = os.getenv("PPI_DB_PATH")
    if configured:
        return Path(configured)
    default = Path(__file__).resolve().parents[2] / "data" / "ppi_history.sqlite3"
    if os.getenv("DATABASE_URL"):
        return default
    try:
        default.parent.mkdir(parents=True, exist_ok=True)
        probe = default.parent / ".write-test"
        probe.touch()
        probe.unlink()
        return default
    except OSError:
        # Restricted application directories fall back to the system temporary directory.
        fallback = Path(tempfile.gettempdir()) / "biolens" / "ppi_history.sqlite3"
        fallback.parent.mkdir(parents=True, exist_ok=True)
        return fallback


DB_PATH = _default_db_path()


def _database_url() -> str | None:
    return os.getenv("DATABASE_URL")


def _adapt_query(query: str) -> str:
    return query.replace("?", "%s") if _database_url() else query


def _execute(db: Any, query: str, params: tuple[Any, ...] = ()) -> Any:
    return db.execute(_adapt_query(query), params)


def connect() -> Any:
    database_url = _database_url()
    if database_url:
        import psycopg
        from psycopg.rows import dict_row

        return psycopg.connect(
            database_url,
            connect_timeout=10,
            prepare_threshold=None,
            row_factory=dict_row,
        )

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH, timeout=20)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    return db


def init_db() -> None:
    with connect() as db:
        if _database_url():
            db.execute("""CREATE TABLE IF NOT EXISTS analyses (
                id TEXT PRIMARY KEY, title TEXT NOT NULL, condition TEXT NOT NULL,
                created_at TEXT NOT NULL, organism TEXT NOT NULL, genes_json TEXT NOT NULL,
                config_json TEXT NOT NULL, results_json TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY, email TEXT NOT NULL UNIQUE,
                display_name TEXT NOT NULL, password_hash TEXT NOT NULL,
                password_salt TEXT NOT NULL, created_at TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS sessions (
                token_hash TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                created_at TEXT NOT NULL, expires_at TEXT NOT NULL)""")
            db.execute("ALTER TABLE analyses ADD COLUMN IF NOT EXISTS user_id TEXT REFERENCES users(id)")
            db.execute("CREATE INDEX IF NOT EXISTS idx_analyses_owner_date ON analyses(user_id, created_at DESC)")
            db.execute("CREATE INDEX IF NOT EXISTS idx_sessions_expiry ON sessions(expires_at)")
            db.execute("""CREATE TABLE IF NOT EXISTS research_datasets (
                id TEXT PRIMARY KEY, analysis_id TEXT NOT NULL REFERENCES analyses(id) ON DELETE CASCADE,
                user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                kind TEXT NOT NULL, name TEXT NOT NULL, source TEXT NOT NULL,
                created_at TEXT NOT NULL, metadata_json TEXT NOT NULL, rows_json TEXT NOT NULL)""")
            db.execute("CREATE INDEX IF NOT EXISTS idx_research_data_owner ON research_datasets(user_id, analysis_id, created_at DESC)")
            return

        db.execute("""CREATE TABLE IF NOT EXISTS analyses (
            id TEXT PRIMARY KEY, title TEXT NOT NULL, condition TEXT NOT NULL,
            created_at TEXT NOT NULL, organism TEXT NOT NULL, genes_json TEXT NOT NULL,
            config_json TEXT NOT NULL, results_json TEXT NOT NULL)""")
        db.execute("""CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY, email TEXT NOT NULL COLLATE NOCASE UNIQUE,
            display_name TEXT NOT NULL, password_hash TEXT NOT NULL,
            password_salt TEXT NOT NULL, created_at TEXT NOT NULL)""")
        db.execute("""CREATE TABLE IF NOT EXISTS sessions (
            token_hash TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            created_at TEXT NOT NULL, expires_at TEXT NOT NULL)""")
        columns = {row["name"] for row in db.execute("PRAGMA table_info(analyses)")}
        if "user_id" not in columns:
            db.execute("ALTER TABLE analyses ADD COLUMN user_id TEXT REFERENCES users(id)")
        db.execute("CREATE INDEX IF NOT EXISTS idx_analyses_owner_date ON analyses(user_id, created_at DESC)")
        db.execute("CREATE INDEX IF NOT EXISTS idx_sessions_expiry ON sessions(expires_at)")
        db.execute("""CREATE TABLE IF NOT EXISTS research_datasets (
            id TEXT PRIMARY KEY, analysis_id TEXT NOT NULL REFERENCES analyses(id) ON DELETE CASCADE,
            user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            kind TEXT NOT NULL, name TEXT NOT NULL, source TEXT NOT NULL,
            created_at TEXT NOT NULL, metadata_json TEXT NOT NULL, rows_json TEXT NOT NULL)""")
        db.execute("CREATE INDEX IF NOT EXISTS idx_research_data_owner ON research_datasets(user_id, analysis_id, created_at DESC)")


def save_analysis(row: dict[str, Any], user_id: str) -> None:
    with connect() as db:
        _execute(db, """INSERT INTO analyses
            (id,title,condition,created_at,organism,genes_json,config_json,results_json,user_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                title=excluded.title, condition=excluded.condition, created_at=excluded.created_at,
                organism=excluded.organism, genes_json=excluded.genes_json, config_json=excluded.config_json,
                results_json=excluded.results_json, user_id=excluded.user_id""",
            (row["id"], row["title"], row["condition"], row["created_at"], row["organism"],
             json.dumps(row["genes"]), json.dumps(row["config"]), json.dumps(row["results"]), user_id))


def list_analyses(user_id: str) -> list[dict[str, Any]]:
    with connect() as db:
        rows = _execute(db, "SELECT id,title,condition,created_at,organism,genes_json,config_json FROM analyses WHERE user_id=? ORDER BY created_at DESC", (user_id,)).fetchall()
    return [{"id": r["id"], "title": r["title"], "condition": r["condition"],
        "created_at": r["created_at"], "organism": r["organism"],
        "genes": json.loads(r["genes_json"]), "config": json.loads(r["config_json"])} for r in rows]


def get_analysis(analysis_id: str, user_id: str) -> dict[str, Any] | None:
    with connect() as db:
        row = _execute(db, "SELECT * FROM analyses WHERE id=? AND user_id=?", (analysis_id, user_id)).fetchone()
    if row is None:
        return None
    return {"id": row["id"], "title": row["title"], "condition": row["condition"],
        "created_at": row["created_at"], "organism": row["organism"],
        "genes": json.loads(row["genes_json"]), "config": json.loads(row["config_json"]),
        "results": json.loads(row["results_json"])}


def create_user(email: str, display_name: str, password_hash: str,
                password_salt: str, created_at: str) -> dict[str, str]:
    user_id = str(uuid.uuid4())
    with connect() as db:
        _execute(db, "INSERT INTO users(id,email,display_name,password_hash,password_salt,created_at) VALUES(?,?,?,?,?,?)",
            (user_id, email, display_name, password_hash, password_salt, created_at))
        # Existing local analyses had no account owner. Attach them to the first
        # account, then keep every later record strictly user-scoped.
        _execute(db, "UPDATE analyses SET user_id=? WHERE user_id IS NULL", (user_id,))
    return {"id": user_id, "email": email, "display_name": display_name}


def get_user_by_email(email: str) -> dict[str, Any] | None:
    with connect() as db:
        row = _execute(db, "SELECT * FROM users WHERE lower(email)=lower(?)", (email,)).fetchone()
    return dict(row) if row else None


def get_user_by_id(user_id: str) -> dict[str, str] | None:
    with connect() as db:
        row = _execute(db, "SELECT id,email,display_name FROM users WHERE id=?", (user_id,)).fetchone()
    return dict(row) if row else None


def save_session(token_hash: str, user_id: str, created_at: str, expires_at: str) -> None:
    with connect() as db:
        _execute(db, "DELETE FROM sessions WHERE expires_at<=?", (created_at,))
        _execute(db, "INSERT INTO sessions(token_hash,user_id,created_at,expires_at) VALUES(?,?,?,?)",
            (token_hash, user_id, created_at, expires_at))


def get_session_user(token_hash: str, now: str) -> dict[str, str] | None:
    with connect() as db:
        row = _execute(db, """SELECT u.id,u.email,u.display_name FROM sessions s
            JOIN users u ON u.id=s.user_id WHERE s.token_hash=? AND s.expires_at>?""",
            (token_hash, now)).fetchone()
    return dict(row) if row else None


def delete_session(token_hash: str) -> None:
    with connect() as db:
        _execute(db, "DELETE FROM sessions WHERE token_hash=?", (token_hash,))


def update_analysis(analysis_id: str, user_id: str, condition: str) -> bool:
    with connect() as db:
        result = _execute(db, "UPDATE analyses SET condition=?, title=? WHERE id=? AND user_id=?",
            (condition, f"{condition or 'PPI analysis'} · updated", analysis_id, user_id))
    return result.rowcount > 0


def delete_analysis(analysis_id: str, user_id: str) -> bool:
    with connect() as db:
        result = _execute(db, "DELETE FROM analyses WHERE id=? AND user_id=?", (analysis_id, user_id))
    return result.rowcount > 0


def save_research_dataset(row: dict[str, Any], user_id: str) -> None:
    with connect() as db:
        _execute(db, """INSERT INTO research_datasets
            (id,analysis_id,user_id,kind,name,source,created_at,metadata_json,rows_json)
            VALUES(?,?,?,?,?,?,?,?,?)""",
            (row["id"], row["analysis_id"], user_id, row["kind"], row["name"], row["source"],
             row["created_at"], json.dumps(row["metadata"]), json.dumps(row["rows"])))


def list_research_datasets(analysis_id: str, user_id: str) -> list[dict[str, Any]]:
    with connect() as db:
        rows = _execute(db, """SELECT id,analysis_id,kind,name,source,created_at,metadata_json,rows_json
            FROM research_datasets WHERE analysis_id=? AND user_id=? ORDER BY created_at DESC""",
            (analysis_id, user_id)).fetchall()
    return [_dataset_record(row) for row in rows]


def get_research_dataset(dataset_id: str, user_id: str) -> dict[str, Any] | None:
    with connect() as db:
        row = _execute(db, """SELECT id,analysis_id,kind,name,source,created_at,metadata_json,rows_json
            FROM research_datasets WHERE id=? AND user_id=?""", (dataset_id, user_id)).fetchone()
    return _dataset_record(row) if row else None


def delete_research_dataset(dataset_id: str, user_id: str) -> bool:
    with connect() as db:
        result = _execute(db, "DELETE FROM research_datasets WHERE id=? AND user_id=?", (dataset_id, user_id))
    return result.rowcount > 0


def _dataset_record(row: Any) -> dict[str, Any]:
    return {"id": row["id"], "analysis_id": row["analysis_id"], "kind": row["kind"],
        "name": row["name"], "source": row["source"], "created_at": row["created_at"],
        "metadata": json.loads(row["metadata_json"]), "rows": json.loads(row["rows_json"])}
