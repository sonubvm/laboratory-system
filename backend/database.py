"""SQLite database initialization and connection helpers."""

from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("LAB_DATA_DIR", BASE_DIR / "data"))
DB_PATH = Path(os.environ.get("LAB_DB_PATH", DATA_DIR / "lab_system.db"))


def ensure_data_dir() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)


def get_connection() -> sqlite3.Connection:
    ensure_data_dir()
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False, timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    return conn


@contextmanager
def db_session() -> Iterator[sqlite3.Connection]:
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS lab_settings (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    lab_name TEXT NOT NULL DEFAULT 'CITY DIAGNOSTIC LABORATORY',
    tagline TEXT NOT NULL DEFAULT 'Computerised Clinical Pathology & Biochemistry Lab',
    address TEXT NOT NULL DEFAULT 'Main Road, Near Hospital Chowk',
    phone TEXT NOT NULL DEFAULT '+91 98765 43210',
    email TEXT NOT NULL DEFAULT '',
    pathologist_name TEXT NOT NULL DEFAULT 'Dr. Pathologist',
    pathologist_qual TEXT NOT NULL DEFAULT 'M.D. (Pathology)',
    technician_name TEXT NOT NULL DEFAULT 'Lab Technician',
    use_letterhead_gap INTEGER NOT NULL DEFAULT 1,
    letterhead_top_mm REAL NOT NULL DEFAULT 30.0,
    show_lab_header INTEGER NOT NULL DEFAULT 0,
    show_barcode INTEGER NOT NULL DEFAULT 1,
    show_signatures INTEGER NOT NULL DEFAULT 0,
    next_lab_no INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS doctors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    qualification TEXT NOT NULL DEFAULT '',
    phone TEXT NOT NULL DEFAULT '',
    hospital TEXT NOT NULL DEFAULT '',
    is_active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS test_panels (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'General',
    price REAL NOT NULL DEFAULT 0.0,
    has_specimen_line INTEGER NOT NULL DEFAULT 0,
    default_specimen TEXT NOT NULL DEFAULT '',
    default_method TEXT NOT NULL DEFAULT '',
    has_interpretation INTEGER NOT NULL DEFAULT 0,
    interpretation_template TEXT NOT NULL DEFAULT '',
    comments_text TEXT NOT NULL DEFAULT '',
    end_of_report_text TEXT NOT NULL DEFAULT '',
    show_unit_column INTEGER NOT NULL DEFAULT 1,
    page_break_before INTEGER NOT NULL DEFAULT 0,
    sort_order INTEGER NOT NULL DEFAULT 100,
    is_active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS test_parameters (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    panel_id INTEGER NOT NULL REFERENCES test_panels(id) ON DELETE CASCADE,
    code TEXT NOT NULL,
    name TEXT NOT NULL,
    group_header TEXT NOT NULL DEFAULT '',
    unit TEXT NOT NULL DEFAULT '',
    input_type TEXT NOT NULL DEFAULT 'numeric',
    options_json TEXT NOT NULL DEFAULT '[]',
    default_value TEXT NOT NULL DEFAULT '',
    formula TEXT NOT NULL DEFAULT '',
    decimal_places INTEGER NOT NULL DEFAULT 2,
    pad_zero INTEGER NOT NULL DEFAULT 0,
    machine_code TEXT NOT NULL DEFAULT '',
    show_normal_range INTEGER NOT NULL DEFAULT 1,
    sort_order INTEGER NOT NULL DEFAULT 100,
    is_active INTEGER NOT NULL DEFAULT 1,
    UNIQUE(panel_id, code)
);

CREATE TABLE IF NOT EXISTS reference_ranges (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    parameter_id INTEGER NOT NULL REFERENCES test_parameters(id) ON DELETE CASCADE,
    sex TEXT NOT NULL DEFAULT 'ALL',
    age_min_years REAL NOT NULL DEFAULT 0.0,
    age_max_years REAL NOT NULL DEFAULT 150.0,
    low_value REAL,
    high_value REAL,
    display_text TEXT NOT NULL DEFAULT '',
    abnormal_when_not_equal TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS patients_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    lab_no TEXT NOT NULL UNIQUE,
    patient_name TEXT NOT NULL,
    age_value REAL NOT NULL DEFAULT 0,
    age_unit TEXT NOT NULL DEFAULT 'YEAR',
    sex TEXT NOT NULL DEFAULT 'M',
    phone TEXT NOT NULL DEFAULT '',
    ref_doctor TEXT NOT NULL DEFAULT 'SELF',
    collection_date TEXT NOT NULL,
    reported_date TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'PENDING',
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS report_panels (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    report_id INTEGER NOT NULL REFERENCES patients_reports(id) ON DELETE CASCADE,
    panel_id INTEGER NOT NULL REFERENCES test_panels(id),
    panel_name_snapshot TEXT NOT NULL,
    specimen TEXT NOT NULL DEFAULT '',
    method TEXT NOT NULL DEFAULT '',
    interpretation TEXT NOT NULL DEFAULT '',
    comments TEXT NOT NULL DEFAULT '',
    reported_at TEXT NOT NULL DEFAULT '',
    page_group INTEGER NOT NULL DEFAULT 1,
    sort_order INTEGER NOT NULL DEFAULT 100
);

CREATE TABLE IF NOT EXISTS report_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    report_panel_id INTEGER NOT NULL REFERENCES report_panels(id) ON DELETE CASCADE,
    parameter_id INTEGER REFERENCES test_parameters(id) ON DELETE SET NULL,
    parameter_code TEXT NOT NULL DEFAULT '',
    parameter_name TEXT NOT NULL,
    group_header TEXT NOT NULL DEFAULT '',
    result_value TEXT NOT NULL DEFAULT '',
    unit TEXT NOT NULL DEFAULT '',
    normal_range_text TEXT NOT NULL DEFAULT '',
    is_abnormal INTEGER NOT NULL DEFAULT 0,
    abnormal_flag TEXT NOT NULL DEFAULT '',
    source TEXT NOT NULL DEFAULT 'MANUAL',
    machine_name TEXT NOT NULL DEFAULT '',
    sort_order INTEGER NOT NULL DEFAULT 100
);

CREATE TABLE IF NOT EXISTS machines (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    protocol TEXT NOT NULL DEFAULT 'HL7_TCP',
    host TEXT NOT NULL DEFAULT '0.0.0.0',
    port INTEGER NOT NULL DEFAULT 5000,
    serial_port TEXT NOT NULL DEFAULT 'COM3',
    baud_rate INTEGER NOT NULL DEFAULT 9600,
    is_enabled INTEGER NOT NULL DEFAULT 1,
    auto_verify INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS machine_param_mappings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    machine_id INTEGER REFERENCES machines(id) ON DELETE CASCADE,
    machine_code TEXT NOT NULL,
    parameter_id INTEGER NOT NULL REFERENCES test_parameters(id) ON DELETE CASCADE,
    UNIQUE(machine_id, machine_code)
);

CREATE TABLE IF NOT EXISTS machine_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    machine_id INTEGER REFERENCES machines(id) ON DELETE SET NULL,
    machine_name TEXT NOT NULL DEFAULT '',
    protocol TEXT NOT NULL DEFAULT '',
    sample_id TEXT NOT NULL DEFAULT '',
    raw_payload TEXT NOT NULL DEFAULT '',
    parsed_json TEXT NOT NULL DEFAULT '{}',
    matched_report_id INTEGER REFERENCES patients_reports(id) ON DELETE SET NULL,
    status TEXT NOT NULL DEFAULT 'UNMATCHED',
    error_message TEXT NOT NULL DEFAULT '',
    received_at TEXT NOT NULL
);
"""


def init_db() -> None:
    with db_session() as conn:
        conn.executescript(SCHEMA_SQL)
        existing_settings = conn.execute("SELECT id FROM lab_settings WHERE id = 1").fetchone()
        if not existing_settings:
            conn.execute("INSERT INTO lab_settings (id) VALUES (1)")
