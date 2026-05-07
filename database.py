import sqlite3
from datetime import datetime

DB_PATH = "showup.db"

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_conn() as conn:
        conn.execute("""
        CREATE TABLE IF NOT EXISTS templates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            concert_title TEXT NOT NULL,
            stage TEXT CHECK(stage IN ('T7', 'T48', 'T4')),
            content TEXT NOT NULL,
            created_at TEXT DEFAULT (datetime('now'))
        )
        """)
        # Tabela dedicada para registrar cliques (atende à exigência de coluna/log específico)
        conn.execute("""
        CREATE TABLE IF NOT EXISTS button_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            template_id INTEGER REFERENCES templates(id),
            action_type TEXT NOT NULL,
            chat_id TEXT DEFAULT 'web_dashboard',
            logged_at TEXT DEFAULT (datetime('now'))
        )
        """)

def save_template(concert_title: str, stage: str, content: str) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO templates (concert_title, stage, content) VALUES (?, ?, ?)",
            (concert_title, stage, content)
        )
        return cur.lastrowid

def get_templates() -> list[dict]:
    with get_conn() as conn:
        return [dict(r) for r in conn.execute("SELECT id, concert_title, stage, created_at FROM templates ORDER BY created_at DESC")]

def get_template(tid: int) -> dict | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM templates WHERE id = ?", (tid,)).fetchone()
        return dict(row) if row else None

def log_button_click(template_id: int, action_type: str, chat_id: str = "web_dashboard"):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO button_logs (template_id, action_type, chat_id) VALUES (?, ?, ?)",
            (template_id, action_type, chat_id)
        )
