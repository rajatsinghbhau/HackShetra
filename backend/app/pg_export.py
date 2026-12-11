"""PostgreSQL Schema & Data Exporter for KrishiKavach production migration."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone


PG_DDL = """-- KrishiKavach Production PostgreSQL Schema & Verified Data Export
-- Generated cleanly from SQLite knowledge base

BEGIN;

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
    brand_names_json JSONB NOT NULL,
    formulation TEXT NOT NULL,
    active_ingredients_json JSONB NOT NULL,
    concentration TEXT NOT NULL,
    manufacturer TEXT NOT NULL,
    registration_information TEXT NOT NULL,
    calibrated_cap_ml DOUBLE PRECISION,
    source_id TEXT NOT NULL REFERENCES sources(id),
    verified_at TEXT NOT NULL,
    record_status TEXT NOT NULL,
    is_demo BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS approved_uses (
    id TEXT PRIMARY KEY,
    product_id TEXT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    crop TEXT NOT NULL,
    crop_kn TEXT NOT NULL,
    pest TEXT NOT NULL,
    pest_kn TEXT NOT NULL,
    dosage_value DOUBLE PRECISION,
    dosage_unit TEXT,
    water_volume_l_per_ha DOUBLE PRECISION,
    treated_area_required BOOLEAN NOT NULL DEFAULT FALSE,
    application_conditions TEXT NOT NULL,
    application_conditions_kn TEXT NOT NULL,
    phi_days INTEGER,
    is_prohibited BOOLEAN NOT NULL DEFAULT FALSE,
    prohibition_reason TEXT,
    prohibition_reason_kn TEXT,
    source_id TEXT NOT NULL REFERENCES sources(id),
    verification_status TEXT NOT NULL,
    verified_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS safety_information (
    id TEXT PRIMARY KEY,
    product_id TEXT NOT NULL UNIQUE REFERENCES products(id) ON DELETE CASCADE,
    toxicity_band TEXT NOT NULL,
    label_warnings_json JSONB NOT NULL,
    label_warnings_kn_json JSONB NOT NULL,
    ppe_json JSONB NOT NULL,
    ppe_kn_json JSONB NOT NULL,
    precautions_json JSONB NOT NULL,
    precautions_kn_json JSONB NOT NULL,
    first_aid_json JSONB NOT NULL,
    first_aid_kn_json JSONB NOT NULL,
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
    quantity_value DOUBLE PRECISION NOT NULL,
    quantity_unit TEXT NOT NULL,
    tank_capacity_l DOUBLE PRECISION,
    phi_days INTEGER,
    phi_source TEXT,
    verification_state TEXT NOT NULL,
    earliest_harvest_date TEXT,
    notes TEXT,
    is_demo BOOLEAN NOT NULL DEFAULT FALSE,
    passport_token TEXT NOT NULL UNIQUE,
    created_at TIMESTAMPTZ NOT NULL
);
"""


def _sql_literal(val: object, bool_col: bool = False) -> str:
    if val is None:
        return "NULL"
    if bool_col:
        return "TRUE" if bool(val) else "FALSE"
    if isinstance(val, (int, float)):
        return str(val)
    escaped = str(val).replace("'", "''")
    return f"'{escaped}'"


def _export_table_rows(
    conn: sqlite3.Connection,
    table: str,
    where_clause: str,
    cols: list[str],
    bool_cols: set[str] | None = None,
    conflict_col: str = "id",
) -> list[str]:
    bool_cols = bool_cols or set()
    rows = conn.execute(f"SELECT {', '.join(cols)} FROM {table}{where_clause}").fetchall()
    out: list[str] = []
    for r in rows:
        vals = ", ".join(_sql_literal(r[c], bool_col=(c in bool_cols)) for c in cols)
        out.append(f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({vals}) ON CONFLICT ({conflict_col}) DO NOTHING;")
    return out


def generate_postgres_sql(conn: sqlite3.Connection, include_demo: bool = False) -> str:
    """Emit PostgreSQL schema and verified `is_demo = 0` data (optionally including demo)."""
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    lines = [
        f"-- Export timestamp: {now_iso}",
        f"-- Include demo fixtures: {include_demo}",
        PG_DDL,
    ]

    where_demo = "" if include_demo else " WHERE is_demo = 0"
    prod_sub = "" if include_demo else " WHERE product_id IN (SELECT id FROM products WHERE is_demo = 0)"

    lines.extend(_export_table_rows(
        conn, "sources", "",
        ["id", "publisher", "document_title", "document_url", "publication_date", "checked_at", "document_version"],
    ))
    lines.extend(_export_table_rows(
        conn, "products", where_demo,
        [
            "id", "product_name", "brand_names_json", "formulation", "active_ingredients_json",
            "concentration", "manufacturer", "registration_information", "calibrated_cap_ml",
            "source_id", "verified_at", "record_status", "is_demo", "created_at", "updated_at",
        ],
        bool_cols={"is_demo"},
    ))
    lines.extend(_export_table_rows(
        conn, "approved_uses", prod_sub,
        [
            "id", "product_id", "crop", "crop_kn", "pest", "pest_kn", "dosage_value", "dosage_unit",
            "water_volume_l_per_ha", "treated_area_required", "application_conditions", "application_conditions_kn",
            "phi_days", "is_prohibited", "prohibition_reason", "prohibition_reason_kn",
            "source_id", "verification_status", "verified_at",
        ],
        bool_cols={"treated_area_required", "is_prohibited"},
    ))
    lines.extend(_export_table_rows(
        conn, "safety_information", prod_sub,
        [
            "id", "product_id", "toxicity_band", "label_warnings_json", "label_warnings_kn_json",
            "ppe_json", "ppe_kn_json", "precautions_json", "precautions_kn_json",
            "first_aid_json", "first_aid_kn_json", "source_id", "verified_at",
        ],
    ))
    lines.extend(_export_table_rows(
        conn, "spray_records", where_demo,
        [
            "id", "farmer_alias", "product_id", "product_name", "formulation", "active_ingredient",
            "crop", "pest", "application_date", "quantity_value", "quantity_unit", "tank_capacity_l",
            "phi_days", "phi_source", "verification_state", "earliest_harvest_date", "notes",
            "is_demo", "passport_token", "created_at",
        ],
        bool_cols={"is_demo"},
    ))
    lines.append("COMMIT;\n")
    return "\n".join(lines)
