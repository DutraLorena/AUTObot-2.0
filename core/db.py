import sqlite3
from pathlib import Path
from typing import Any, Iterable

DB_PATH = Path(__file__).resolve().parent.parent / "autobot.db"

def conn() -> sqlite3.Connection:
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys = ON;")
    return c

def exec_sql(sql: str, params: Iterable[Any] = ()):
    with conn() as c:
        c.execute(sql, params)
        c.commit()

def fetch_all(sql: str, params: Iterable[Any] = ()):
    with conn() as c:
        return c.execute(sql, params).fetchall()

def fetch_one(sql: str, params: Iterable[Any] = ()):
    with conn() as c:
        return c.execute(sql, params).fetchone()

def init_db():
    # Users + roles
    exec_sql("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        full_name TEXT NOT NULL,
        role TEXT NOT NULL CHECK(role IN ('ADMIN','GERENTE','COORDENADOR','PESQUISADOR','LOJISTA')),
        region TEXT, -- usado para COORDENADOR / PESQUISADOR
        password_hash BLOB NOT NULL,
        active INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    );
    """)

    # Globals (ex. parâmetros do sistema)
    exec_sql("""
    CREATE TABLE IF NOT EXISTS globals (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL,
        updated_at TEXT NOT NULL DEFAULT (datetime('now'))
    );
    """)

    # Marca/Modelo gerenciados internamente (além da FIPE, se você quiser padronizar)
    exec_sql("""
    CREATE TABLE IF NOT EXISTS brands (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL
    );
    """)
    exec_sql("""
    CREATE TABLE IF NOT EXISTS models (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        brand_id INTEGER NOT NULL,
        name TEXT NOT NULL,
        UNIQUE(brand_id, name),
        FOREIGN KEY(brand_id) REFERENCES brands(id) ON DELETE CASCADE
    );
    """)

    # Stores + aprovação
    exec_sql("""
    CREATE TABLE IF NOT EXISTS stores (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        region TEXT NOT NULL,
        city TEXT,
        address TEXT,
        created_by_user_id INTEGER,
        status TEXT NOT NULL DEFAULT 'PENDING' CHECK(status IN ('PENDING','APPROVED','REJECTED')),
        reviewed_by_user_id INTEGER,
        reviewed_at TEXT,
        review_notes TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        FOREIGN KEY(created_by_user_id) REFERENCES users(id),
        FOREIGN KEY(reviewed_by_user_id) REFERENCES users(id)
    );
    """)

    # Atribuição semanal: coordenador define quais lojas cada pesquisador deve visitar
    exec_sql("""
    CREATE TABLE IF NOT EXISTS weekly_assignments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        week_start_date TEXT NOT NULL, -- YYYY-MM-DD (segunda)
        coordinator_user_id INTEGER NOT NULL,
        researcher_user_id INTEGER NOT NULL,
        store_id INTEGER NOT NULL,
        status TEXT NOT NULL DEFAULT 'ASSIGNED' CHECK(status IN ('ASSIGNED','DONE','CANCELLED')),
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        UNIQUE(week_start_date, researcher_user_id, store_id),
        FOREIGN KEY(coordinator_user_id) REFERENCES users(id),
        FOREIGN KEY(researcher_user_id) REFERENCES users(id),
        FOREIGN KEY(store_id) REFERENCES stores(id)
    );
    """)

    # Pesquisa (header) + aprovação
    exec_sql("""
    CREATE TABLE IF NOT EXISTS surveys (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        store_id INTEGER NOT NULL,
        researcher_user_id INTEGER NOT NULL,
        region TEXT NOT NULL,
        survey_date TEXT NOT NULL DEFAULT (date('now')),
        status TEXT NOT NULL DEFAULT 'PENDING' CHECK(status IN ('PENDING','APPROVED','REJECTED')),
        reviewed_by_user_id INTEGER,
        reviewed_at TEXT,
        review_notes TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        FOREIGN KEY(store_id) REFERENCES stores(id),
        FOREIGN KEY(researcher_user_id) REFERENCES users(id),
        FOREIGN KEY(reviewed_by_user_id) REFERENCES users(id)
    );
    """)

    # Itens da pesquisa (veículos)
    exec_sql("""
    CREATE TABLE IF NOT EXISTS survey_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        survey_id INTEGER NOT NULL,
        brand TEXT NOT NULL,
        model TEXT NOT NULL,
        price REAL NOT NULL,
        year_model INTEGER,
        year_fabrication INTEGER,
        optional_features TEXT, -- texto livre/JSON
        notes TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        FOREIGN KEY(survey_id) REFERENCES surveys(id) ON DELETE CASCADE
    );
    """)

    # Logs de consulta pública (sem login)
    exec_sql("""
    CREATE TABLE IF NOT EXISTS public_query_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        vehicle_type TEXT NOT NULL,
        brand TEXT,
        model TEXT,
        year TEXT,
        fipe_code TEXT,
        result_value TEXT,
        reference_month TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    );
    """)

    # Batch: médias mensais por (brand, model)
    exec_sql("""
    CREATE TABLE IF NOT EXISTS monthly_averages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        year_month TEXT NOT NULL, -- YYYY-MM
        brand TEXT NOT NULL,
        model TEXT NOT NULL,
        avg_price REAL NOT NULL,
        sample_count INTEGER NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        UNIQUE(year_month, brand, model)
    );
    """)

def seed_admin_if_needed():
    from core.auth import hash_password
    # cria admin padrão se não existir nenhum ADMIN
    admin = fetch_one("SELECT id FROM users WHERE role='ADMIN' LIMIT 1")
    if admin:
        return
    exec_sql(
        "INSERT INTO users(username, full_name, role, region, password_hash) VALUES(?,?,?,?,?)",
        ("admin", "Lorena Dutra", "ADMIN", None, hash_password("admin123"))
    )
