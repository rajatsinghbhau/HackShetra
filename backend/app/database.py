"""SQLite database initialization, migrations, and safe connection helpers.

Designed with clean SQL queries so migrating to PostgreSQL only requires swapping
the connection driver and placeholder syntax.
"""

from __future__ import annotations

import shutil
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from .config import get_settings


SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS sources (
    id TEXT PRIMARY KEY,
    publisher TEXT NOT NULL,
    document_title TEXT NOT NULL,
    document_url TEXT NOT NULL,
    publication_date TEXT NOT NULL,
    checked_at TEXT NOT NULL,
    document_version TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS products (
    id TEXT PRIMARY KEY,
    product_name TEXT NOT NULL,
    brand_names_json TEXT NOT NULL DEFAULT '[]',
    formulation TEXT NOT NULL,
    active_ingredients_json TEXT NOT NULL,
    concentration TEXT NOT NULL,
    manufacturer TEXT NOT NULL,
    registration_information TEXT NOT NULL,
    calibrated_cap_ml REAL,
    source_id TEXT NOT NULL REFERENCES sources(id),
    verified_at TEXT NOT NULL,
    record_status TEXT NOT NULL DEFAULT 'VERIFIED',
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS approved_uses (
    id TEXT PRIMARY KEY,
    product_id TEXT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    crop TEXT NOT NULL,
    crop_kn TEXT NOT NULL,
    pest TEXT NOT NULL,
    pest_kn TEXT NOT NULL,
    dosage_value REAL,
    dosage_unit TEXT,
    water_volume_l_per_ha REAL,
    treated_area_required INTEGER NOT NULL DEFAULT 0,
    application_conditions TEXT NOT NULL,
    application_conditions_kn TEXT NOT NULL,
    phi_days INTEGER,
    is_prohibited INTEGER NOT NULL DEFAULT 0,
    prohibition_reason TEXT,
    prohibition_reason_kn TEXT,
    source_id TEXT NOT NULL REFERENCES sources(id),
    verification_status TEXT NOT NULL DEFAULT 'VERIFIED',
    verified_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS safety_information (
    id TEXT PRIMARY KEY,
    product_id TEXT NOT NULL UNIQUE REFERENCES products(id) ON DELETE CASCADE,
    toxicity_band TEXT NOT NULL,
    label_warnings_json TEXT NOT NULL,
    label_warnings_kn_json TEXT NOT NULL,
    ppe_json TEXT NOT NULL,
    ppe_kn_json TEXT NOT NULL,
    precautions_json TEXT NOT NULL,
    precautions_kn_json TEXT NOT NULL,
    first_aid_json TEXT NOT NULL,
    first_aid_kn_json TEXT NOT NULL,
    source_id TEXT NOT NULL REFERENCES sources(id),
    verified_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS spray_records (
    id TEXT PRIMARY KEY,
    farmer_alias TEXT NOT NULL,
    product_id TEXT REFERENCES products(id) ON DELETE SET NULL,
    product_name TEXT NOT NULL,
    formulation TEXT NOT NULL,
    active_ingredient TEXT NOT NULL,
    crop TEXT NOT NULL,
    pest TEXT NOT NULL,
    application_date TEXT NOT NULL,
    quantity_value REAL NOT NULL,
    quantity_unit TEXT NOT NULL,
    tank_capacity_l REAL,
    phi_days INTEGER,
    phi_source TEXT,
    verification_state TEXT NOT NULL,
    earliest_harvest_date TEXT,
    notes TEXT,
    is_demo INTEGER NOT NULL DEFAULT 0,
    passport_token TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS scan_sessions (
    id TEXT PRIMARY KEY,
    extracted_json TEXT NOT NULL,
    ocr_provider TEXT NOT NULL,
    ai_provider TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS pending_verifications (
    id TEXT PRIMARY KEY,
    product_name TEXT NOT NULL,
    formulation TEXT NOT NULL,
    active_ingredients_json TEXT NOT NULL DEFAULT '[]',
    crop TEXT,
    pest TEXT,
    web_summary TEXT,
    source_urls_json TEXT NOT NULL DEFAULT '[]',
    status TEXT NOT NULL DEFAULT 'PENDING_ADMIN',
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_products_name ON products(product_name);
CREATE INDEX IF NOT EXISTS idx_approved_uses_product_crop ON approved_uses(product_id, crop);
CREATE INDEX IF NOT EXISTS idx_spray_records_demo ON spray_records(is_demo, application_date DESC);
"""


def ensure_db_dir(db_path: str) -> Path:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def init_db(db_path: str | None = None) -> None:
    settings = get_settings()
    target = ensure_db_dir(db_path or settings.krishikavach_db_path)
    conn = sqlite3.connect(str(target))
    try:
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA synchronous = NORMAL;")
        conn.executescript(SCHEMA_SQL)
        conn.commit()
    finally:
        conn.close()


@contextmanager
def get_db(db_path: str | None = None) -> Iterator[sqlite3.Connection]:
    settings = get_settings()
    target = ensure_db_dir(db_path or settings.krishikavach_db_path)
    conn = sqlite3.connect(str(target))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def backup_database(db_path: str | None = None) -> Path:
    settings = get_settings()
    src = Path(db_path or settings.krishikavach_db_path)
    backup_dir = src.parent / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    dest = backup_dir / f"krishikavach-{stamp}.db"
    shutil.copy2(src, dest)
    return dest
