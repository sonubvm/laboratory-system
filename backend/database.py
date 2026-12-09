"""Dual-backend database layer: SQLite (offline local PC) and PostgreSQL (persistent cloud via DATABASE_URL)."""

from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Sequence

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("LAB_DATA_DIR", BASE_DIR / "data"))
DB_PATH = Path(os.environ.get("LAB_DB_PATH", DATA_DIR / "lab_system.db"))
DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()
IS_POSTGRES = DATABASE_URL.startswith("postgres://") or DATABASE_URL.startswith("postgresql://")

if IS_POSTGRES:
    import psycopg
    from psycopg.rows import dict_row


def ensure_data_dir() -> None:
    if not IS_POSTGRES:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)


def _adapt_sql(sql: str) -> str:
    """Translate '?' placeholders to '%s' for PostgreSQL."""
    if not IS_POSTGRES:
        return sql
    out: List[str] = []
    in_sq = False
    for ch in sql:
        if ch == "'":
            in_sq = not in_sq
            out.append(ch)
        elif ch == "?" and not in_sq:
            out.append("%s")
        else:
            out.append(ch)
    return "".join(out)


class DBWrapper:
    """Unified SQLite / PostgreSQL connection wrapper returning plain dicts."""

    def __init__(self, raw_conn: Any) -> None:
        self._conn = raw_conn

    def execute(self, sql: str, params: Sequence[Any] = ()) -> Any:
        adapted = _adapt_sql(sql)
        return self._conn.execute(adapted, tuple(params))

    def insert(self, sql: str, params: Sequence[Any] = ()) -> int:
        adapted = _adapt_sql(sql).rstrip().rstrip(";")
        if IS_POSTGRES:
            if "RETURNING" not in adapted.upper():
                adapted = f"{adapted} RETURNING id"
            cur = self._conn.execute(adapted, tuple(params))
            row = cur.fetchone()
            return int(row["id"]) if row else 0
        cur = self._conn.execute(adapted, tuple(params))
        return int(cur.lastrowid)

    def fetchone(self, sql: str, params: Sequence[Any] = ()) -> Optional[Dict[str, Any]]:
        cur = self.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            return None
        return dict(row)

    def fetchall(self, sql: str, params: Sequence[Any] = ()) -> List[Dict[str, Any]]:
        cur = self.execute(sql, params)
        return [dict(r) for r in cur.fetchall()]

    def fetchscalar(self, sql: str, params: Sequence[Any] = (), default: Any = None) -> Any:
        cur = self.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            return default
        if isinstance(row, dict):
            return next(iter(row.values()))
        return row[0]

    def executescript(self, sql: str) -> None:
        if IS_POSTGRES:
            for stmt in [s.strip() for s in sql.split(";") if s.strip()]:
                self._conn.execute(stmt)
        else:
            self._conn.executescript(sql)


def get_connection() -> DBWrapper:
    ensure_data_dir()
    if IS_POSTGRES:
        raw = psycopg.connect(DATABASE_URL, row_factory=dict_row)
        return DBWrapper(raw)
    raw_sqlite = sqlite3.connect(str(DB_PATH), check_same_thread=False, timeout=30.0)
    raw_sqlite.row_factory = sqlite3.Row
    raw_sqlite.execute("PRAGMA foreign_keys = ON;")
    raw_sqlite.execute("PRAGMA journal_mode = WAL;")
    return DBWrapper(raw_sqlite)


@contextmanager
def db_session() -> Iterator[DBWrapper]:
    conn = get_connection()
    try:
        yield conn
        conn._conn.commit()
    except Exception:
        conn._conn.rollback()
        raise
    finally:
        conn._conn.close()


SCHEMA_SQL_SQLITE = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    email TEXT NOT NULL DEFAULT '',
    full_name TEXT NOT NULL,
    lab_name TEXT NOT NULL DEFAULT 'CITY DIAGNOSTIC LABORATORY',
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'LAB_OWNER',
    owner_user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS user_sessions (
    token TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    expires_at TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS lab_settings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    lab_name TEXT NOT NULL DEFAULT 'CITY DIAGNOSTIC LABORATORY',
    tagline TEXT NOT NULL DEFAULT 'Computerised Clinical Pathology & Biochemistry Lab',
    address TEXT NOT NULL DEFAULT 'Main Road, Near Hospital Chowk',
    phone TEXT NOT NULL DEFAULT '+91 98765 43210',
    email TEXT NOT NULL DEFAULT '',
    pathologist_name TEXT NOT NULL DEFAULT 'Dr. Pathologist',
    pathologist_qual TEXT NOT NULL DEFAULT 'M.D. (Pathology)',
    technician_name TEXT NOT NULL DEFAULT 'Lab Technician',
    second_doctor_name TEXT NOT NULL DEFAULT '',
    second_doctor_qual TEXT NOT NULL DEFAULT '',
    use_letterhead_gap INTEGER NOT NULL DEFAULT 1,
    letterhead_top_mm REAL NOT NULL DEFAULT 30.0,
    show_lab_header INTEGER NOT NULL DEFAULT 0,
    show_barcode INTEGER NOT NULL DEFAULT 1,
    show_signatures INTEGER NOT NULL DEFAULT 0,
    print_font_size INTEGER NOT NULL DEFAULT 12,
    auto_print_receipt INTEGER NOT NULL DEFAULT 0,
    next_lab_no INTEGER NOT NULL DEFAULT 1,
    lab_no_prefix TEXT NOT NULL DEFAULT '',
    financial_year TEXT NOT NULL DEFAULT '2026-27',
    enable_sms_whatsapp INTEGER NOT NULL DEFAULT 1,
    sms_template TEXT NOT NULL DEFAULT 'Dear {patient_name}, your lab report (Lab No: {lab_no}) at {lab_name} is ready. Bill: Rs.{net_amount}, Due: Rs.{due_amount}.',
    receipt_footer TEXT NOT NULL DEFAULT 'Thank you! Reports can also be collected online.'
);

CREATE TABLE IF NOT EXISTS doctors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    qualification TEXT NOT NULL DEFAULT '',
    phone TEXT NOT NULL DEFAULT '',
    hospital TEXT NOT NULL DEFAULT '',
    commission_percent REAL NOT NULL DEFAULT 20.0,
    commission_type TEXT NOT NULL DEFAULT 'PERCENT',
    is_active INTEGER NOT NULL DEFAULT 1,
    UNIQUE(user_id, name)
);

CREATE TABLE IF NOT EXISTS doctor_payouts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    doctor_id INTEGER NOT NULL REFERENCES doctors(id) ON DELETE CASCADE,
    amount REAL NOT NULL DEFAULT 0.0,
    payment_date TEXT NOT NULL,
    payment_mode TEXT NOT NULL DEFAULT 'CASH',
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS test_panels (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    code TEXT NOT NULL,
    short_name TEXT NOT NULL DEFAULT '',
    name TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'General',
    panel_type TEXT NOT NULL DEFAULT 'STANDARD',
    price REAL NOT NULL DEFAULT 0.0,
    has_specimen_line INTEGER NOT NULL DEFAULT 0,
    default_specimen TEXT NOT NULL DEFAULT '',
    default_method TEXT NOT NULL DEFAULT '',
    has_interpretation INTEGER NOT NULL DEFAULT 0,
    interpretation_template TEXT NOT NULL DEFAULT '',
    narrative_template_json TEXT NOT NULL DEFAULT '{}',
    comments_text TEXT NOT NULL DEFAULT '',
    end_of_report_text TEXT NOT NULL DEFAULT '',
    show_unit_column INTEGER NOT NULL DEFAULT 1,
    page_break_before INTEGER NOT NULL DEFAULT 0,
    sort_order INTEGER NOT NULL DEFAULT 100,
    is_active INTEGER NOT NULL DEFAULT 1,
    UNIQUE(user_id, code)
);

CREATE TABLE IF NOT EXISTS company_rate_cards (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    code TEXT NOT NULL,
    name TEXT NOT NULL,
    discount_percent REAL NOT NULL DEFAULT 0.0,
    is_default INTEGER NOT NULL DEFAULT 0,
    is_active INTEGER NOT NULL DEFAULT 1,
    UNIQUE(user_id, code)
);

CREATE TABLE IF NOT EXISTS company_panel_prices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    company_id INTEGER NOT NULL REFERENCES company_rate_cards(id) ON DELETE CASCADE,
    panel_id INTEGER NOT NULL REFERENCES test_panels(id) ON DELETE CASCADE,
    custom_price REAL NOT NULL DEFAULT 0.0,
    UNIQUE(company_id, panel_id)
);

CREATE TABLE IF NOT EXISTS microbiology_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    item_type TEXT NOT NULL,
    name TEXT NOT NULL,
    code TEXT NOT NULL DEFAULT '',
    sort_order INTEGER NOT NULL DEFAULT 100,
    is_active INTEGER NOT NULL DEFAULT 1,
    UNIQUE(user_id, item_type, name)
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
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    lab_no TEXT NOT NULL,
    patient_name TEXT NOT NULL,
    age_value REAL NOT NULL DEFAULT 0,
    age_unit TEXT NOT NULL DEFAULT 'YEAR',
    sex TEXT NOT NULL DEFAULT 'M',
    phone TEXT NOT NULL DEFAULT '',
    address TEXT NOT NULL DEFAULT '',
    doctor_id INTEGER REFERENCES doctors(id) ON DELETE SET NULL,
    ref_doctor TEXT NOT NULL DEFAULT 'SELF',
    collection_date TEXT NOT NULL,
    reported_date TEXT NOT NULL,
    report_date_iso TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'PENDING',
    gross_amount REAL NOT NULL DEFAULT 0.0,
    discount_amount REAL NOT NULL DEFAULT 0.0,
    net_amount REAL NOT NULL DEFAULT 0.0,
    paid_amount REAL NOT NULL DEFAULT 0.0,
    due_amount REAL NOT NULL DEFAULT 0.0,
    payment_mode TEXT NOT NULL DEFAULT 'CASH',
    commission_percent REAL NOT NULL DEFAULT 0.0,
    commission_amount REAL NOT NULL DEFAULT 0.0,
    notes TEXT NOT NULL DEFAULT '',
    company_id INTEGER,
    company_name TEXT NOT NULL DEFAULT 'GENERAL',
    created_by_user_id INTEGER,
    created_by_username TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE(user_id, lab_no)
);

CREATE TABLE IF NOT EXISTS report_panels (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    report_id INTEGER NOT NULL REFERENCES patients_reports(id) ON DELETE CASCADE,
    panel_id INTEGER NOT NULL REFERENCES test_panels(id) ON DELETE CASCADE,
    panel_name_snapshot TEXT NOT NULL,
    panel_type_snapshot TEXT NOT NULL DEFAULT 'STANDARD',
    price_snapshot REAL NOT NULL DEFAULT 0.0,
    specimen TEXT NOT NULL DEFAULT '',
    method TEXT NOT NULL DEFAULT '',
    interpretation TEXT NOT NULL DEFAULT '',
    comments TEXT NOT NULL DEFAULT '',
    culture_data_json TEXT NOT NULL DEFAULT '{}',
    narrative_data_json TEXT NOT NULL DEFAULT '{}',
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
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    protocol TEXT NOT NULL DEFAULT 'HL7_TCP',
    host TEXT NOT NULL DEFAULT '0.0.0.0',
    port INTEGER NOT NULL DEFAULT 5100,
    serial_port TEXT NOT NULL DEFAULT 'COM3',
    baud_rate INTEGER NOT NULL DEFAULT 9600,
    is_enabled INTEGER NOT NULL DEFAULT 1,
    auto_verify INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    UNIQUE(user_id, name)
);

CREATE TABLE IF NOT EXISTS machine_param_mappings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    machine_id INTEGER REFERENCES machines(id) ON DELETE CASCADE,
    machine_code TEXT NOT NULL,
    parameter_id INTEGER NOT NULL REFERENCES test_parameters(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS machine_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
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


def _postgres_schema() -> str:
    s = SCHEMA_SQL_SQLITE.replace("INTEGER PRIMARY KEY AUTOINCREMENT", "SERIAL PRIMARY KEY")
    s = s.replace("REAL", "DOUBLE PRECISION")
    return s


def _sqlite_migrate_legacy(conn: DBWrapper) -> None:
    tables = {
        r["name"]
        for r in conn.fetchall("SELECT name FROM sqlite_master WHERE type='table'")
    }
    if "lab_settings" not in tables:
        return

    cols = {r["name"] for r in conn.fetchall("PRAGMA table_info(lab_settings)")}
    if "user_id" in cols:
        return

    conn._conn.execute("PRAGMA foreign_keys = OFF;")
    conn._conn.execute("PRAGMA legacy_alter_table = ON;")
    try:
        conn.executescript(
            """
            ALTER TABLE lab_settings RENAME TO _old_lab_settings;
            ALTER TABLE doctors RENAME TO _old_doctors;
            ALTER TABLE test_panels RENAME TO _old_test_panels;
            ALTER TABLE patients_reports RENAME TO _old_patients_reports;
            ALTER TABLE report_panels RENAME TO _old_report_panels;
            ALTER TABLE machines RENAME TO _old_machines;
            ALTER TABLE machine_param_mappings RENAME TO _old_machine_param_mappings;
            ALTER TABLE machine_logs RENAME TO _old_machine_logs;
            """
        )
        conn.executescript(SCHEMA_SQL_SQLITE)

        from backend.auth import hash_password
        from backend.logic import now_iso

        now = now_iso()
        old_s = conn.fetchone("SELECT * FROM _old_lab_settings LIMIT 1") or {}
        uid = conn.insert(
            """
            INSERT INTO users (username, email, full_name, lab_name, password_hash, role, is_active, created_at)
            VALUES (?, ?, ?, ?, ?, 'LAB_OWNER', 1, ?)
            """,
            ("demo", "", "Demo Lab Owner", old_s.get("lab_name", "CITY DIAGNOSTIC LABORATORY"), hash_password("demo123"), now),
        )
        conn.execute(
            """
            INSERT INTO lab_settings (
                user_id, lab_name, tagline, address, phone, email, pathologist_name, pathologist_qual,
                technician_name, use_letterhead_gap, letterhead_top_mm, show_lab_header,
                show_barcode, show_signatures, next_lab_no
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                uid,
                old_s.get("lab_name", "CITY DIAGNOSTIC LABORATORY"),
                old_s.get("tagline", "Computerised Clinical Pathology & Biochemistry Lab"),
                old_s.get("address", ""),
                old_s.get("phone", ""),
                old_s.get("email", ""),
                old_s.get("pathologist_name", "Dr. Pathologist"),
                old_s.get("pathologist_qual", "M.D. (Pathology)"),
                old_s.get("technician_name", "Lab Technician"),
                old_s.get("use_letterhead_gap", 1),
                old_s.get("letterhead_top_mm", 30.0),
                old_s.get("show_lab_header", 0),
                old_s.get("show_barcode", 1),
                old_s.get("show_signatures", 0),
                old_s.get("next_lab_no", 1),
            ),
        )
        for d in conn.fetchall("SELECT * FROM _old_doctors"):
            conn.execute(
                "INSERT INTO doctors (id, user_id, name, qualification, phone, hospital, commission_percent, is_active) VALUES (?, ?, ?, ?, ?, ?, 20.0, ?)",
                (d["id"], uid, d["name"], d["qualification"], d["phone"], d["hospital"], d["is_active"]),
            )
        for tp in conn.fetchall("SELECT * FROM _old_test_panels"):
            conn.execute(
                """
                INSERT INTO test_panels (
                    id, user_id, code, name, category, price, has_specimen_line, default_specimen,
                    default_method, has_interpretation, interpretation_template, comments_text,
                    end_of_report_text, show_unit_column, page_break_before, sort_order, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    tp["id"], uid, tp["code"], tp["name"], tp["category"], tp["price"],
                    tp["has_specimen_line"], tp["default_specimen"], tp["default_method"],
                    tp["has_interpretation"], tp["interpretation_template"], tp["comments_text"],
                    tp["end_of_report_text"], tp["show_unit_column"], tp["page_break_before"],
                    tp["sort_order"], tp["is_active"],
                ),
            )
        for pr in conn.fetchall("SELECT * FROM _old_patients_reports"):
            conn.execute(
                """
                INSERT INTO patients_reports (
                    id, user_id, lab_no, patient_name, age_value, age_unit, sex, phone,
                    ref_doctor, collection_date, reported_date, status, notes, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    pr["id"], uid, pr["lab_no"], pr["patient_name"], pr["age_value"], pr["age_unit"],
                    pr["sex"], pr["phone"], pr["ref_doctor"], pr["collection_date"], pr["reported_date"],
                    pr["status"], pr["notes"], pr["created_at"], pr["updated_at"],
                ),
            )
        for rp in conn.fetchall("SELECT * FROM _old_report_panels"):
            conn.execute(
                """
                INSERT INTO report_panels (
                    id, report_id, panel_id, panel_name_snapshot, price_snapshot, specimen, method,
                    interpretation, comments, reported_at, page_group, sort_order
                ) VALUES (?, ?, ?, ?, 0.0, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    rp["id"], rp["report_id"], rp["panel_id"], rp["panel_name_snapshot"],
                    rp["specimen"], rp["method"], rp["interpretation"], rp["comments"],
                    rp["reported_at"], rp["page_group"], rp["sort_order"],
                ),
            )
        for m in conn.fetchall("SELECT * FROM _old_machines"):
            conn.execute(
                """
                INSERT INTO machines (id, user_id, name, protocol, host, port, serial_port, baud_rate, is_enabled, auto_verify, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (m["id"], uid, m["name"], m["protocol"], m["host"], m["port"], m["serial_port"], m["baud_rate"], m["is_enabled"], m["auto_verify"], m["created_at"]),
            )
        for mp in conn.fetchall("SELECT * FROM _old_machine_param_mappings"):
            conn.execute(
                "INSERT INTO machine_param_mappings (id, user_id, machine_id, machine_code, parameter_id) VALUES (?, ?, ?, ?, ?)",
                (mp["id"], uid, mp["machine_id"], mp["machine_code"], mp["parameter_id"]),
            )
        for ml in conn.fetchall("SELECT * FROM _old_machine_logs"):
            conn.execute(
                """
                INSERT INTO machine_logs (id, user_id, machine_id, machine_name, protocol, sample_id, raw_payload, parsed_json, matched_report_id, status, error_message, received_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (ml["id"], uid, ml["machine_id"], ml["machine_name"], ml["protocol"], ml["sample_id"], ml["raw_payload"], ml["parsed_json"], ml["matched_report_id"], ml["status"], ml["error_message"], ml["received_at"]),
            )

        conn.executescript(
            """
            DROP TABLE _old_lab_settings;
            DROP TABLE _old_doctors;
            DROP TABLE _old_test_panels;
            DROP TABLE _old_patients_reports;
            DROP TABLE _old_report_panels;
            DROP TABLE _old_machines;
            DROP TABLE _old_machine_param_mappings;
            DROP TABLE _old_machine_logs;
            """
        )
    finally:
        conn._conn.execute("PRAGMA legacy_alter_table = OFF;")
        conn._conn.execute("PRAGMA foreign_keys = ON;")


def _sqlite_repair_old_fk_refs(conn: DBWrapper) -> None:
    """Repair any foreign key references pointing to _old_* tables left by SQLite alter-table behavior."""
    bad = conn.fetchall("SELECT name FROM sqlite_master WHERE type='table' AND sql LIKE '%_old_%'")
    if not bad:
        return

    conn._conn.execute("PRAGMA foreign_keys = OFF;")
    conn._conn.execute("PRAGMA legacy_alter_table = ON;")
    try:
        bad_names = {r["name"] for r in bad}
        # Include dependent child tables if parent is rebuilt
        if "test_parameters" in bad_names:
            bad_names.update({"reference_ranges", "report_results", "machine_param_mappings"})

        # Rebuild in safe order: backup rows -> drop -> recreate from SCHEMA_SQL_SQLITE -> restore rows
        backups = {}
        for tname in list(bad_names):
            backups[tname] = conn.fetchall(f"SELECT * FROM {tname}")
            conn._conn.execute(f"DROP TABLE IF EXISTS {tname};")

        conn.executescript(SCHEMA_SQL_SQLITE)

        for tname, rows in backups.items():
            if not rows:
                continue
            cols = list(rows[0].keys())
            placeholders = ",".join("?" for _ in cols)
            col_list = ",".join(cols)
            for row in rows:
                conn.execute(
                    f"INSERT INTO {tname} ({col_list}) VALUES ({placeholders})",
                    [row[c] for c in cols],
                )
    finally:
        conn._conn.execute("PRAGMA legacy_alter_table = OFF;")
        conn._conn.execute("PRAGMA foreign_keys = ON;")


_ADDITIVE_MIGRATIONS = [
    ("users", "owner_user_id", "INTEGER"),
    ("lab_settings", "second_doctor_name", "TEXT NOT NULL DEFAULT ''"),
    ("lab_settings", "second_doctor_qual", "TEXT NOT NULL DEFAULT ''"),
    ("lab_settings", "print_font_size", "INTEGER NOT NULL DEFAULT 12"),
    ("lab_settings", "auto_print_receipt", "INTEGER NOT NULL DEFAULT 0"),
    ("lab_settings", "lab_no_prefix", "TEXT NOT NULL DEFAULT ''"),
    ("lab_settings", "financial_year", "TEXT NOT NULL DEFAULT '2026-27'"),
    ("lab_settings", "enable_sms_whatsapp", "INTEGER NOT NULL DEFAULT 1"),
    (
        "lab_settings",
        "sms_template",
        "TEXT NOT NULL DEFAULT 'Dear {patient_name}, your lab report (Lab No: {lab_no}) at {lab_name} is ready. Bill: Rs.{net_amount}, Due: Rs.{due_amount}.'",
    ),
    ("test_panels", "short_name", "TEXT NOT NULL DEFAULT ''"),
    ("test_panels", "panel_type", "TEXT NOT NULL DEFAULT 'STANDARD'"),
    ("test_panels", "narrative_template_json", "TEXT NOT NULL DEFAULT '{}'"),
    ("patients_reports", "company_id", "INTEGER"),
    ("patients_reports", "company_name", "TEXT NOT NULL DEFAULT 'GENERAL'"),
    ("patients_reports", "created_by_user_id", "INTEGER"),
    ("patients_reports", "created_by_username", "TEXT NOT NULL DEFAULT ''"),
    ("report_panels", "panel_type_snapshot", "TEXT NOT NULL DEFAULT 'STANDARD'"),
    ("report_panels", "culture_data_json", "TEXT NOT NULL DEFAULT '{}'"),
    ("report_panels", "narrative_data_json", "TEXT NOT NULL DEFAULT '{}'"),
]


def _ensure_additive_columns(conn: DBWrapper) -> None:
    """Safely add new columns to existing SQLite or PostgreSQL databases without touching user data."""
    if IS_POSTGRES:
        for tbl, col, ddl in _ADDITIVE_MIGRATIONS:
            conn.execute(f"ALTER TABLE {tbl} ADD COLUMN IF NOT EXISTS {col} {ddl}")
        return

    cache: Dict[str, set[str]] = {}
    for tbl, col, ddl in _ADDITIVE_MIGRATIONS:
        if tbl not in cache:
            cache[tbl] = {r["name"] for r in conn.fetchall(f"PRAGMA table_info({tbl})")}
        if col not in cache[tbl]:
            conn.execute(f"ALTER TABLE {tbl} ADD COLUMN {col} {ddl}")
            cache[tbl].add(col)


def init_db() -> None:
    with db_session() as conn:
        if not IS_POSTGRES:
            _sqlite_migrate_legacy(conn)
            _sqlite_repair_old_fk_refs(conn)
            conn.executescript(SCHEMA_SQL_SQLITE)
        else:
            conn.executescript(_postgres_schema())
        _ensure_additive_columns(conn)
