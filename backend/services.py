"""Service layer for Test Master, Patient Reports, Reference Range evaluation, and Machine Ingestion."""

from __future__ import annotations

import json
import sqlite3
from typing import Any, Dict, List, Optional, Tuple

from backend.database import db_session
from backend.logic import (
    age_to_years,
    evaluate_formula,
    evaluate_result,
    now_display,
    now_iso,
    pick_reference_range,
    today_display,
)


def _format_numeric_value(val: str, pad_zero: int = 0) -> str:
    s = (val or "").strip()
    if not s or pad_zero <= 0:
        return s
    if s.isdigit() and len(s) < pad_zero:
        return s.zfill(pad_zero)
    return s


def get_settings() -> Dict[str, Any]:
    with db_session() as conn:
        row = conn.execute("SELECT * FROM lab_settings WHERE id = 1").fetchone()
        return dict(row) if row else {}


def update_settings(data: Dict[str, Any]) -> Dict[str, Any]:
    allowed = {
        "lab_name", "tagline", "address", "phone", "email",
        "pathologist_name", "pathologist_qual", "technician_name",
        "use_letterhead_gap", "letterhead_top_mm", "show_lab_header",
        "show_barcode", "show_signatures", "next_lab_no",
    }
    updates = {k: v for k, v in data.items() if k in allowed}
    if not updates:
        return get_settings()
    cols = ", ".join(f"{k} = ?" for k in updates.keys())
    vals = list(updates.values())
    with db_session() as conn:
        conn.execute(f"UPDATE lab_settings SET {cols} WHERE id = 1", vals)
    return get_settings()


def list_doctors() -> List[Dict[str, Any]]:
    with db_session() as conn:
        rows = conn.execute("SELECT * FROM doctors WHERE is_active = 1 ORDER BY name").fetchall()
        return [dict(r) for r in rows]


def create_doctor(data: Dict[str, Any]) -> Dict[str, Any]:
    with db_session() as conn:
        conn.execute(
            """
            INSERT INTO doctors (name, qualification, phone, hospital, is_active)
            VALUES (?, ?, ?, ?, 1)
            ON CONFLICT(name) DO UPDATE SET
                qualification = excluded.qualification,
                phone = excluded.phone,
                hospital = excluded.hospital,
                is_active = 1
            """,
            (
                data["name"].strip().upper(),
                data.get("qualification", "").strip(),
                data.get("phone", "").strip(),
                data.get("hospital", "").strip(),
            ),
        )
        row = conn.execute("SELECT * FROM doctors WHERE name = ?", (data["name"].strip().upper(),)).fetchone()
        return dict(row)


def list_panels(include_inactive: bool = False) -> List[Dict[str, Any]]:
    with db_session() as conn:
        where = "" if include_inactive else "WHERE is_active = 1"
        panels = [
            dict(r)
            for r in conn.execute(
                f"SELECT * FROM test_panels {where} ORDER BY sort_order, id"
            ).fetchall()
        ]
        for panel in panels:
            params = [
                dict(p)
                for p in conn.execute(
                    "SELECT * FROM test_parameters WHERE panel_id = ? AND is_active = 1 ORDER BY sort_order, id",
                    (panel["id"],),
                ).fetchall()
            ]
            for param in params:
                try:
                    param["options"] = json.loads(param.get("options_json") or "[]")
                except Exception:
                    param["options"] = []
                param["reference_ranges"] = [
                    dict(rr)
                    for rr in conn.execute(
                        "SELECT * FROM reference_ranges WHERE parameter_id = ? ORDER BY id",
                        (param["id"],),
                    ).fetchall()
                ]
            panel["parameters"] = params
        return panels


def create_panel(data: Dict[str, Any]) -> Dict[str, Any]:
    with db_session() as conn:
        cur = conn.execute(
            """
            INSERT INTO test_panels (
                code, name, category, price, has_specimen_line, default_specimen, default_method,
                has_interpretation, interpretation_template, comments_text, end_of_report_text,
                show_unit_column, page_break_before, sort_order, is_active
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
            """,
            (
                data["code"].strip().upper(),
                data["name"].strip(),
                data.get("category", "General").strip(),
                float(data.get("price", 0.0)),
                int(bool(data.get("has_specimen_line", False))),
                data.get("default_specimen", "").strip(),
                data.get("default_method", "").strip(),
                int(bool(data.get("has_interpretation", False))),
                data.get("interpretation_template", "").strip(),
                data.get("comments_text", "").strip(),
                data.get("end_of_report_text", "").strip(),
                int(bool(data.get("show_unit_column", True))),
                int(bool(data.get("page_break_before", False))),
                int(data.get("sort_order", 100)),
            ),
        )
        panel_id = int(cur.lastrowid)
        for idx, p in enumerate(data.get("parameters", []), start=1):
            _upsert_parameter_conn(conn, panel_id, p, default_sort=idx * 10)
    return next(p for p in list_panels(include_inactive=True) if p["id"] == panel_id)


def update_panel(panel_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
    with db_session() as conn:
        conn.execute(
            """
            UPDATE test_panels SET
                code = ?, name = ?, category = ?, price = ?,
                has_specimen_line = ?, default_specimen = ?, default_method = ?,
                has_interpretation = ?, interpretation_template = ?, comments_text = ?,
                end_of_report_text = ?, show_unit_column = ?, page_break_before = ?,
                sort_order = ?
            WHERE id = ?
            """,
            (
                data["code"].strip().upper(),
                data["name"].strip(),
                data.get("category", "General").strip(),
                float(data.get("price", 0.0)),
                int(bool(data.get("has_specimen_line", False))),
                data.get("default_specimen", "").strip(),
                data.get("default_method", "").strip(),
                int(bool(data.get("has_interpretation", False))),
                data.get("interpretation_template", "").strip(),
                data.get("comments_text", "").strip(),
                data.get("end_of_report_text", "").strip(),
                int(bool(data.get("show_unit_column", True))),
                int(bool(data.get("page_break_before", False))),
                int(data.get("sort_order", 100)),
                panel_id,
            ),
        )
    return next(p for p in list_panels(include_inactive=True) if p["id"] == panel_id)


def _upsert_parameter_conn(
    conn: sqlite3.Connection, panel_id: int, p: Dict[str, Any], default_sort: int = 100
) -> int:
    param_id = p.get("id")
    opts_json = json.dumps(p.get("options", []))
    if param_id:
        conn.execute(
            """
            UPDATE test_parameters SET
                code = ?, name = ?, group_header = ?, unit = ?, input_type = ?,
                options_json = ?, default_value = ?, formula = ?, decimal_places = ?,
                pad_zero = ?, machine_code = ?, show_normal_range = ?, sort_order = ?, is_active = 1
            WHERE id = ? AND panel_id = ?
            """,
            (
                p["code"].strip().upper(),
                p["name"].strip(),
                p.get("group_header", "").strip(),
                p.get("unit", "").strip(),
                p.get("input_type", "numeric"),
                opts_json,
                p.get("default_value", ""),
                p.get("formula", "").strip(),
                int(p.get("decimal_places", 2)),
                int(p.get("pad_zero", 0)),
                p.get("machine_code", "").strip().upper(),
                int(bool(p.get("show_normal_range", True))),
                int(p.get("sort_order", default_sort)),
                param_id,
                panel_id,
            ),
        )
    else:
        cur = conn.execute(
            """
            INSERT INTO test_parameters (
                panel_id, code, name, group_header, unit, input_type, options_json,
                default_value, formula, decimal_places, pad_zero, machine_code,
                show_normal_range, sort_order, is_active
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
            """,
            (
                panel_id,
                p["code"].strip().upper(),
                p["name"].strip(),
                p.get("group_header", "").strip(),
                p.get("unit", "").strip(),
                p.get("input_type", "numeric"),
                opts_json,
                p.get("default_value", ""),
                p.get("formula", "").strip(),
                int(p.get("decimal_places", 2)),
                int(p.get("pad_zero", 0)),
                p.get("machine_code", "").strip().upper(),
                int(bool(p.get("show_normal_range", True))),
                int(p.get("sort_order", default_sort)),
            ),
        )
        param_id = int(cur.lastrowid)

    if "reference_ranges" in p:
        conn.execute("DELETE FROM reference_ranges WHERE parameter_id = ?", (param_id,))
        for rr in p.get("reference_ranges", []):
            low = rr.get("low_value")
            high = rr.get("high_value")
            conn.execute(
                """
                INSERT INTO reference_ranges (
                    parameter_id, sex, age_min_years, age_max_years,
                    low_value, high_value, display_text, abnormal_when_not_equal
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    param_id,
                    (rr.get("sex") or "ALL").upper(),
                    float(rr.get("age_min_years", 0.0)),
                    float(rr.get("age_max_years", 150.0)),
                    float(low) if low not in (None, "") else None,
                    float(high) if high not in (None, "") else None,
                    rr.get("display_text", "").strip(),
                    rr.get("abnormal_when_not_equal", "").strip(),
                ),
            )
    return int(param_id)


def add_or_update_parameter(panel_id: int, p: Dict[str, Any]) -> Dict[str, Any]:
    with db_session() as conn:
        _upsert_parameter_conn(conn, panel_id, p)
    return next(pl for pl in list_panels(include_inactive=True) if pl["id"] == panel_id)


def delete_parameter(param_id: int) -> None:
    with db_session() as conn:
        conn.execute("UPDATE test_parameters SET is_active = 0 WHERE id = ?", (param_id,))


def delete_panel(panel_id: int) -> None:
    with db_session() as conn:
        conn.execute("UPDATE test_panels SET is_active = 0 WHERE id = ?", (panel_id,))


def _hydrate_report(conn: sqlite3.Connection, row: sqlite3.Row) -> Dict[str, Any]:
    rep = dict(row)
    panels = [
        dict(rp)
        for rp in conn.execute(
            """
            SELECT rp.*, tp.has_specimen_line, tp.has_interpretation, tp.show_unit_column, tp.end_of_report_text
            FROM report_panels rp
            JOIN test_panels tp ON tp.id = rp.panel_id
            WHERE rp.report_id = ?
            ORDER BY rp.page_group, rp.sort_order, rp.id
            """,
            (rep["id"],),
        ).fetchall()
    ]
    for rp in panels:
        results = []
        for rr in conn.execute(
            """
            SELECT rr.*, tp.input_type, tp.options_json, tp.formula, tp.decimal_places, tp.pad_zero
            FROM report_results rr
            LEFT JOIN test_parameters tp ON tp.id = rr.parameter_id
            WHERE rr.report_panel_id = ?
            ORDER BY rr.sort_order, rr.id
            """,
            (rp["id"],),
        ).fetchall():
            d = dict(rr)
            try:
                d["options"] = json.loads(d.get("options_json") or "[]")
            except Exception:
                d["options"] = []
            results.append(d)
        rp["results"] = results
    rep["panels"] = panels
    return rep


def list_reports(search: str = "", status: str = "") -> List[Dict[str, Any]]:
    with db_session() as conn:
        query = "SELECT * FROM patients_reports WHERE 1=1"
        params: List[Any] = []
        if search.strip():
            like = f"%{search.strip()}%"
            query += " AND (lab_no LIKE ? OR patient_name LIKE ? OR ref_doctor LIKE ? OR phone LIKE ?)"
            params.extend([like, like, like, like])
        if status.strip():
            query += " AND status = ?"
            params.append(status.strip().upper())
        query += " ORDER BY id DESC LIMIT 200"
        rows = conn.execute(query, params).fetchall()
        reports = []
        for r in rows:
            d = dict(r)
            p_names = conn.execute(
                "SELECT panel_name_snapshot FROM report_panels WHERE report_id = ? ORDER BY sort_order, id",
                (d["id"],),
            ).fetchall()
            d["panel_names"] = [x[0] for x in p_names]
            reports.append(d)
        return reports


def get_report(report_id: int) -> Optional[Dict[str, Any]]:
    with db_session() as conn:
        row = conn.execute("SELECT * FROM patients_reports WHERE id = ?", (report_id,)).fetchone()
        if not row:
            return None
        return _hydrate_report(conn, row)


def get_report_by_lab_no(lab_no: str) -> Optional[Dict[str, Any]]:
    with db_session() as conn:
        row = conn.execute("SELECT * FROM patients_reports WHERE lab_no = ?", (lab_no.strip(),)).fetchone()
        if not row:
            return None
        return _hydrate_report(conn, row)


def _evaluate_panel_results_conn(
    conn: sqlite3.Connection,
    report_id: int,
    sex: str,
    age_years: float,
    recompute_formulas: bool = False,
) -> None:
    """Re-evaluate reference ranges, abnormal flags, and optional formulas across a report."""
    panels = conn.execute("SELECT * FROM report_panels WHERE report_id = ?", (report_id,)).fetchall()
    # Build global code -> value map across report for cross-parameter formulas
    values_by_code: Dict[str, str] = {}
    all_rows = conn.execute(
        """
        SELECT rr.*, tp.formula, tp.decimal_places, tp.pad_zero, tp.show_normal_range
        FROM report_results rr
        JOIN report_panels rp ON rp.id = rr.report_panel_id
        LEFT JOIN test_parameters tp ON tp.id = rr.parameter_id
        WHERE rp.report_id = ?
        """,
        (report_id,),
    ).fetchall()
    for row in all_rows:
        if row["parameter_code"]:
            values_by_code[row["parameter_code"]] = row["result_value"] or ""

    for row in all_rows:
        val = row["result_value"] or ""
        if recompute_formulas and row["formula"] and not val:
            calc = evaluate_formula(row["formula"], values_by_code, int(row["decimal_places"] or 2))
            if calc is not None:
                val = calc
                values_by_code[row["parameter_code"]] = val

        val = _format_numeric_value(val, int(row["pad_zero"] or 0))
        norm_text = row["normal_range_text"] or ""
        is_abn = False
        flag = ""
        if row["parameter_id"]:
            ranges = [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM reference_ranges WHERE parameter_id = ?", (row["parameter_id"],)
                ).fetchall()
            ]
            picked = pick_reference_range(ranges, sex, age_years)
            if picked:
                if row["show_normal_range"] in (1, None):
                    norm_text = picked["display_text"]
                else:
                    norm_text = ""
                is_abn, flag = evaluate_result(val, picked)
        conn.execute(
            """
            UPDATE report_results
            SET result_value = ?, normal_range_text = ?, is_abnormal = ?, abnormal_flag = ?
            WHERE id = ?
            """,
            (val, norm_text, 1 if is_abn else 0, flag, row["id"]),
        )


def _add_panel_to_report_conn(
    conn: sqlite3.Connection,
    report_id: int,
    panel_id: int,
    sex: str,
    age_years: float,
    page_group: Optional[int] = None,
    sort_order: int = 100,
) -> int:
    p_row = conn.execute("SELECT * FROM test_panels WHERE id = ?", (panel_id,)).fetchone()
    if not p_row:
        raise ValueError(f"Panel {panel_id} not found")
    pg = page_group if page_group is not None else (2 if p_row["page_break_before"] else 1)
    rp_cur = conn.execute(
        """
        INSERT INTO report_panels (
            report_id, panel_id, panel_name_snapshot, specimen, method,
            interpretation, comments, reported_at, page_group, sort_order
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            report_id,
            panel_id,
            p_row["name"],
            p_row["default_specimen"],
            p_row["default_method"],
            p_row["interpretation_template"],
            p_row["comments_text"],
            now_display(),
            pg,
            sort_order,
        ),
    )
    rp_id = int(rp_cur.lastrowid)
    params = conn.execute(
        "SELECT * FROM test_parameters WHERE panel_id = ? AND is_active = 1 ORDER BY sort_order, id",
        (panel_id,),
    ).fetchall()
    for param in params:
        ranges = [
            dict(r)
            for r in conn.execute("SELECT * FROM reference_ranges WHERE parameter_id = ?", (param["id"],)).fetchall()
        ]
        picked = pick_reference_range(ranges, sex, age_years)
        val = param["default_value"] or ""
        is_abn, flag = evaluate_result(val, picked)
        norm_text = picked["display_text"] if (picked and param["show_normal_range"]) else ""
        conn.execute(
            """
            INSERT INTO report_results (
                report_panel_id, parameter_id, parameter_code, parameter_name, group_header,
                result_value, unit, normal_range_text, is_abnormal, abnormal_flag,
                source, machine_name, sort_order
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'MANUAL', '', ?)
            """,
            (
                rp_id,
                param["id"],
                param["code"],
                param["name"],
                param["group_header"],
                val,
                param["unit"],
                norm_text,
                1 if is_abn else 0,
                flag,
                param["sort_order"],
            ),
        )
    return rp_id


def create_report(data: Dict[str, Any]) -> Dict[str, Any]:
    now = now_iso()
    with db_session() as conn:
        lab_no = (data.get("lab_no") or "").strip()
        if not lab_no:
            s_row = conn.execute("SELECT next_lab_no FROM lab_settings WHERE id = 1").fetchone()
            next_no = int(s_row["next_lab_no"]) if s_row else 19
            while conn.execute("SELECT 1 FROM patients_reports WHERE lab_no = ?", (str(next_no),)).fetchone():
                next_no += 1
            lab_no = str(next_no)
            conn.execute("UPDATE lab_settings SET next_lab_no = ? WHERE id = 1", (next_no + 1,))

        sex = (data.get("sex") or "M").strip().upper()
        age_val = float(data.get("age_value") or 0)
        age_unit = (data.get("age_unit") or "YEAR").strip().upper()
        age_years = age_to_years(age_val, age_unit)

        ref_doc = (data.get("ref_doctor") or "SELF").strip().upper()
        if ref_doc:
            conn.execute("INSERT OR IGNORE INTO doctors (name) VALUES (?)", (ref_doc,))

        cur = conn.execute(
            """
            INSERT INTO patients_reports (
                lab_no, patient_name, age_value, age_unit, sex, phone, ref_doctor,
                collection_date, reported_date, status, notes, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                lab_no,
                data["patient_name"].strip().upper(),
                age_val,
                age_unit,
                sex,
                data.get("phone", "").strip(),
                ref_doc,
                data.get("collection_date") or today_display(),
                data.get("reported_date") or now_display(),
                data.get("status", "PENDING"),
                data.get("notes", ""),
                now,
                now,
            ),
        )
        report_id = int(cur.lastrowid)

        panel_ids = data.get("panel_ids") or []
        for idx, pid in enumerate(panel_ids, start=1):
            _add_panel_to_report_conn(conn, report_id, int(pid), sex, age_years, sort_order=idx * 10)

        row = conn.execute("SELECT * FROM patients_reports WHERE id = ?", (report_id,)).fetchone()
        return _hydrate_report(conn, row)


def update_report(report_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
    now = now_iso()
    with db_session() as conn:
        existing = conn.execute("SELECT * FROM patients_reports WHERE id = ?", (report_id,)).fetchone()
        if not existing:
            raise ValueError("Report not found")

        sex = (data.get("sex", existing["sex"]) or "M").strip().upper()
        age_val = float(data.get("age_value", existing["age_value"]))
        age_unit = (data.get("age_unit", existing["age_unit"]) or "YEAR").strip().upper()
        age_years = age_to_years(age_val, age_unit)

        ref_doc = (data.get("ref_doctor", existing["ref_doctor"]) or "SELF").strip().upper()
        if ref_doc:
            conn.execute("INSERT OR IGNORE INTO doctors (name) VALUES (?)", (ref_doc,))

        conn.execute(
            """
            UPDATE patients_reports SET
                lab_no = ?, patient_name = ?, age_value = ?, age_unit = ?, sex = ?,
                phone = ?, ref_doctor = ?, collection_date = ?, reported_date = ?,
                status = ?, notes = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                (data.get("lab_no", existing["lab_no"]) or "").strip(),
                (data.get("patient_name", existing["patient_name"]) or "").strip().upper(),
                age_val,
                age_unit,
                sex,
                (data.get("phone", existing["phone"]) or "").strip(),
                ref_doc,
                data.get("collection_date", existing["collection_date"]),
                data.get("reported_date", existing["reported_date"]),
                data.get("status", existing["status"]),
                data.get("notes", existing["notes"]),
                now,
                report_id,
            ),
        )

        # Sync selected panels if panel_ids supplied
        if "panel_ids" in data and data["panel_ids"] is not None:
            wanted = [int(x) for x in data["panel_ids"]]
            current_rows = conn.execute(
                "SELECT id, panel_id FROM report_panels WHERE report_id = ?", (report_id,)
            ).fetchall()
            current_map = {r["panel_id"]: r["id"] for r in current_rows}
            for curr_pid, rp_id in current_map.items():
                if curr_pid not in wanted:
                    conn.execute("DELETE FROM report_panels WHERE id = ?", (rp_id,))
            for idx, pid in enumerate(wanted, start=1):
                if pid not in current_map:
                    _add_panel_to_report_conn(conn, report_id, pid, sex, age_years, sort_order=idx * 10)

        # Update panel metadata & result values if supplied
        for p_upd in data.get("panels", []):
            rp_id = p_upd.get("id")
            if not rp_id:
                continue
            conn.execute(
                """
                UPDATE report_panels SET
                    specimen = ?, method = ?, interpretation = ?, comments = ?,
                    reported_at = ?, page_group = ?
                WHERE id = ? AND report_id = ?
                """,
                (
                    p_upd.get("specimen", ""),
                    p_upd.get("method", ""),
                    p_upd.get("interpretation", ""),
                    p_upd.get("comments", ""),
                    p_upd.get("reported_at", now_display()),
                    int(p_upd.get("page_group", 1)),
                    rp_id,
                    report_id,
                ),
            )
            for r_upd in p_upd.get("results", []):
                rr_id = r_upd.get("id")
                if not rr_id:
                    continue
                conn.execute(
                    """
                    UPDATE report_results SET
                        result_value = ?, source = COALESCE(?, source)
                    WHERE id = ? AND report_panel_id = ?
                    """,
                    (
                        str(r_upd.get("result_value", "")),
                        r_upd.get("source"),
                        rr_id,
                        rp_id,
                    ),
                )

        _evaluate_panel_results_conn(
            conn,
            report_id,
            sex,
            age_years,
            recompute_formulas=bool(data.get("auto_calculate", False)),
        )

        row = conn.execute("SELECT * FROM patients_reports WHERE id = ?", (report_id,)).fetchone()
        return _hydrate_report(conn, row)


def delete_report(report_id: int) -> None:
    with db_session() as conn:
        conn.execute("DELETE FROM patients_reports WHERE id = ?", (report_id,))


def ingest_machine_payload(
    *,
    machine_id: Optional[int],
    machine_name: str,
    protocol: str,
    sample_id: str,
    raw_payload: str,
    parsed_results: Dict[str, str],
) -> Dict[str, Any]:
    """Match incoming machine results to a patient report by Lab No. / Sample ID and auto-populate values."""
    now = now_iso()
    sid = (sample_id or "").strip()
    matched_report_id: Optional[int] = None
    applied_count = 0
    status = "UNMATCHED"
    error_message = ""

    with db_session() as conn:
        if sid:
            rep = conn.execute(
                "SELECT * FROM patients_reports WHERE lab_no = ?", (sid,)
            ).fetchone()
            if rep:
                matched_report_id = int(rep["id"])
                sex = (rep["sex"] or "M").upper()
                age_years = age_to_years(float(rep["age_value"]), rep["age_unit"])

                # Build mapping dictionary: machine_code -> parameter_id
                code_to_param_id: Dict[str, int] = {}
                global_maps = conn.execute(
                    "SELECT machine_code, parameter_id FROM machine_param_mappings WHERE machine_id IS NULL"
                ).fetchall()
                for m in global_maps:
                    code_to_param_id[m["machine_code"].upper()] = int(m["parameter_id"])
                if machine_id:
                    spec_maps = conn.execute(
                        "SELECT machine_code, parameter_id FROM machine_param_mappings WHERE machine_id = ?",
                        (machine_id,),
                    ).fetchall()
                    for m in spec_maps:
                        code_to_param_id[m["machine_code"].upper()] = int(m["parameter_id"])

                # Also map directly by test_parameters.machine_code and test_parameters.code
                for tp in conn.execute("SELECT id, code, machine_code FROM test_parameters WHERE is_active = 1").fetchall():
                    if tp["machine_code"]:
                        code_to_param_id.setdefault(tp["machine_code"].upper(), int(tp["id"]))
                    code_to_param_id.setdefault(tp["code"].upper(), int(tp["id"]))

                # Ensure required panels exist on the report if machine sends params for an unselected panel
                mapped_param_vals: Dict[int, str] = {}
                for mcode, val in parsed_results.items():
                    pid = code_to_param_id.get(mcode.strip().upper())
                    if pid:
                        mapped_param_vals[pid] = val

                if mapped_param_vals:
                    existing_rps = conn.execute(
                        "SELECT id, panel_id FROM report_panels WHERE report_id = ?", (matched_report_id,)
                    ).fetchall()
                    existing_panel_ids = {r["panel_id"] for r in existing_rps}
                    param_panel_rows = conn.execute(
                        f"SELECT id, panel_id FROM test_parameters WHERE id IN ({','.join('?' for _ in mapped_param_vals)})",
                        list(mapped_param_vals.keys()),
                    ).fetchall()
                    for pp in param_panel_rows:
                        if pp["panel_id"] not in existing_panel_ids:
                            _add_panel_to_report_conn(conn, matched_report_id, pp["panel_id"], sex, age_years)
                            existing_panel_ids.add(pp["panel_id"])

                    for param_id, val in mapped_param_vals.items():
                        cur = conn.execute(
                            """
                            UPDATE report_results
                            SET result_value = ?, source = 'MACHINE', machine_name = ?
                            WHERE parameter_id = ? AND report_panel_id IN (
                                SELECT id FROM report_panels WHERE report_id = ?
                            )
                            """,
                            (str(val), machine_name, param_id, matched_report_id),
                        )
                        applied_count += cur.rowcount

                    _evaluate_panel_results_conn(conn, matched_report_id, sex, age_years, recompute_formulas=True)
                    new_status = "IN_PROGRESS" if rep["status"] == "PENDING" else rep["status"]
                    conn.execute(
                        "UPDATE patients_reports SET status = ?, reported_date = ?, updated_at = ? WHERE id = ?",
                        (new_status, now_display(), now, matched_report_id),
                    )
                    status = "MATCHED"
                else:
                    status = "UNMATCHED"
                    error_message = "No parameter codes matched test master mappings."
            else:
                status = "UNMATCHED"
                error_message = f"No patient report found with Lab No. '{sid}'"
        else:
            status = "ERROR"
            error_message = "Sample ID / Lab No. missing in analyzer packet"

        log_cur = conn.execute(
            """
            INSERT INTO machine_logs (
                machine_id, machine_name, protocol, sample_id, raw_payload,
                parsed_json, matched_report_id, status, error_message, received_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                machine_id,
                machine_name,
                protocol,
                sid,
                raw_payload,
                json.dumps(parsed_results),
                matched_report_id,
                status,
                error_message,
                now,
            ),
        )
        log_id = int(log_cur.lastrowid)

    return {
        "log_id": log_id,
        "status": status,
        "sample_id": sid,
        "matched_report_id": matched_report_id,
        "applied_count": applied_count,
        "parsed_results": parsed_results,
        "error_message": error_message,
    }


def attach_machine_log_to_report(log_id: int, lab_no: str) -> Dict[str, Any]:
    with db_session() as conn:
        log = conn.execute("SELECT * FROM machine_logs WHERE id = ?", (log_id,)).fetchone()
        if not log:
            raise ValueError("Machine log not found")
        parsed = json.loads(log["parsed_json"] or "{}")
    return ingest_machine_payload(
        machine_id=log["machine_id"],
        machine_name=log["machine_name"] or "Manual Attach",
        protocol=log["protocol"] or "MANUAL",
        sample_id=lab_no,
        raw_payload=log["raw_payload"],
        parsed_results=parsed,
    )
