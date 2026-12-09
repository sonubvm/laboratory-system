"""Multi-user service layer: Settings, Doctors & Commissions, Billing, Reports, Backup, and Machine Ingestion."""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from backend.database import DBWrapper, db_session
from backend.logic import (
    age_to_years,
    display_to_iso_date,
    evaluate_formula,
    evaluate_result,
    now_display,
    now_iso,
    pick_reference_range,
    today_display,
    today_iso,
)


def _format_numeric_value(val: str, pad_zero: int = 0) -> str:
    s = (val or "").strip()
    if not s or pad_zero <= 0:
        return s
    if s.isdigit() and len(s) < pad_zero:
        return s.zfill(pad_zero)
    return s


# ==================== LAB SETTINGS (PER USER) ====================

def get_settings(user_id: int) -> Dict[str, Any]:
    with db_session() as conn:
        row = conn.fetchone("SELECT * FROM lab_settings WHERE user_id = ?", (user_id,))
        return row or {}


def update_settings(user_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
    allowed = {
        "lab_name", "tagline", "address", "phone", "email",
        "pathologist_name", "pathologist_qual", "technician_name",
        "second_doctor_name", "second_doctor_qual",
        "use_letterhead_gap", "letterhead_top_mm", "show_lab_header",
        "show_barcode", "show_signatures", "print_font_size", "auto_print_receipt",
        "next_lab_no", "lab_no_prefix", "financial_year",
        "enable_sms_whatsapp", "sms_template", "receipt_footer",
    }
    updates = {k: v for k, v in data.items() if k in allowed}
    if not updates:
        return get_settings(user_id)
    cols = ", ".join(f"{k} = ?" for k in updates.keys())
    vals = list(updates.values()) + [user_id]
    with db_session() as conn:
        conn.execute(f"UPDATE lab_settings SET {cols} WHERE user_id = ?", vals)
        if "lab_name" in updates and str(updates["lab_name"]).strip():
            conn.execute("UPDATE users SET lab_name = ? WHERE id = ? OR owner_user_id = ?", (str(updates["lab_name"]).strip(), user_id, user_id))
    return get_settings(user_id)


# ==================== DOCTORS & COMMISSION LEDGER ====================

def list_doctors(user_id: int) -> List[Dict[str, Any]]:
    with db_session() as conn:
        return conn.fetchall(
            "SELECT * FROM doctors WHERE user_id = ? AND is_active = 1 ORDER BY name",
            (user_id,),
        )


def upsert_doctor(user_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
    name = (data.get("name") or "").strip().upper()
    if not name:
        raise ValueError("Doctor name is required")
    qual = (data.get("qualification") or "").strip()
    phone = (data.get("phone") or "").strip()
    hosp = (data.get("hospital") or "").strip()
    comm_pct = round(float(data.get("commission_percent") if data.get("commission_percent") not in (None, "") else 20.0), 2)
    comm_type = (data.get("commission_type") or "PERCENT").strip().upper()
    if comm_type not in ("PERCENT", "FIXED"):
        comm_type = "PERCENT"

    with db_session() as conn:
        doc_id = data.get("id")
        if doc_id:
            conn.execute(
                """
                UPDATE doctors SET name = ?, qualification = ?, phone = ?, hospital = ?,
                    commission_percent = ?, commission_type = ?, is_active = 1
                WHERE id = ? AND user_id = ?
                """,
                (name, qual, phone, hosp, comm_pct, comm_type, int(doc_id), user_id),
            )
            row = conn.fetchone("SELECT * FROM doctors WHERE id = ? AND user_id = ?", (int(doc_id), user_id))
            return row or {}

        existing = conn.fetchone("SELECT * FROM doctors WHERE user_id = ? AND name = ?", (user_id, name))
        if existing:
            conn.execute(
                """
                UPDATE doctors SET qualification = ?, phone = ?, hospital = ?,
                    commission_percent = ?, commission_type = ?, is_active = 1
                WHERE id = ?
                """,
                (qual, phone, hosp, comm_pct, comm_type, existing["id"]),
            )
            return conn.fetchone("SELECT * FROM doctors WHERE id = ?", (existing["id"],)) or {}

        new_id = conn.insert(
            """
            INSERT INTO doctors (user_id, name, qualification, phone, hospital, commission_percent, commission_type, is_active)
            VALUES (?, ?, ?, ?, ?, ?, ?, 1)
            """,
            (user_id, name, qual, phone, hosp, comm_pct, comm_type),
        )
        return conn.fetchone("SELECT * FROM doctors WHERE id = ?", (new_id,)) or {}


def delete_doctor(user_id: int, doctor_id: int) -> None:
    with db_session() as conn:
        conn.execute("UPDATE doctors SET is_active = 0 WHERE id = ? AND user_id = ?", (doctor_id, user_id))


def list_doctors_with_summary(user_id: int, from_date: str = "", to_date: str = "") -> List[Dict[str, Any]]:
    with db_session() as conn:
        docs = conn.fetchall(
            "SELECT * FROM doctors WHERE user_id = ? AND is_active = 1 ORDER BY name",
            (user_id,),
        )
        out: List[Dict[str, Any]] = []
        for d in docs:
            q = """
                SELECT COUNT(*) AS cnt,
                       COALESCE(SUM(gross_amount), 0) AS total_gross,
                       COALESCE(SUM(discount_amount), 0) AS total_discount,
                       COALESCE(SUM(net_amount), 0) AS total_net,
                       COALESCE(SUM(paid_amount), 0) AS total_paid,
                       COALESCE(SUM(due_amount), 0) AS total_due,
                       COALESCE(SUM(commission_amount), 0) AS total_commission
                FROM patients_reports
                WHERE user_id = ? AND (doctor_id = ? OR (doctor_id IS NULL AND UPPER(ref_doctor) = ?))
            """
            params: List[Any] = [user_id, d["id"], d["name"].upper()]
            if from_date.strip():
                q += " AND report_date_iso >= ?"
                params.append(from_date.strip())
            if to_date.strip():
                q += " AND report_date_iso <= ?"
                params.append(to_date.strip())
            agg = conn.fetchone(q, params) or {}

            pq = "SELECT COALESCE(SUM(amount), 0) AS paid_out FROM doctor_payouts WHERE user_id = ? AND doctor_id = ?"
            p_params: List[Any] = [user_id, d["id"]]
            if from_date.strip():
                pq += " AND payment_date >= ?"
                p_params.append(from_date.strip())
            if to_date.strip():
                pq += " AND payment_date <= ?"
                p_params.append(to_date.strip())
            paid_out = float(conn.fetchscalar(pq, p_params, 0.0) or 0.0)

            tot_comm = round(float(agg.get("total_commission") or 0.0), 2)
            out.append({
                **d,
                "total_patients": int(agg.get("cnt") or 0),
                "total_gross": round(float(agg.get("total_gross") or 0.0), 2),
                "total_discount": round(float(agg.get("total_discount") or 0.0), 2),
                "total_net": round(float(agg.get("total_net") or 0.0), 2),
                "total_paid_by_patients": round(float(agg.get("total_paid") or 0.0), 2),
                "total_due_by_patients": round(float(agg.get("total_due") or 0.0), 2),
                "total_commission": tot_comm,
                "total_payouts": round(paid_out, 2),
                "balance_payable": round(tot_comm - paid_out, 2),
            })
        return out


def get_doctor_ledger(user_id: int, doctor_id: int, from_date: str = "", to_date: str = "") -> Dict[str, Any]:
    with db_session() as conn:
        doc = conn.fetchone("SELECT * FROM doctors WHERE id = ? AND user_id = ?", (doctor_id, user_id))
        if not doc:
            raise ValueError("Doctor not found")

        q = """
            SELECT * FROM patients_reports
            WHERE user_id = ? AND (doctor_id = ? OR (doctor_id IS NULL AND UPPER(ref_doctor) = ?))
        """
        params: List[Any] = [user_id, doctor_id, doc["name"].upper()]
        if from_date.strip():
            q += " AND report_date_iso >= ?"
            params.append(from_date.strip())
        if to_date.strip():
            q += " AND report_date_iso <= ?"
            params.append(to_date.strip())
        q += " ORDER BY report_date_iso DESC, id DESC"

        reports = conn.fetchall(q, params)
        for rep in reports:
            rps = conn.fetchall(
                "SELECT panel_name_snapshot, price_snapshot FROM report_panels WHERE report_id = ? ORDER BY sort_order, id",
                (rep["id"],),
            )
            rep["tests"] = [r["panel_name_snapshot"] for r in rps]

        pq = "SELECT * FROM doctor_payouts WHERE user_id = ? AND doctor_id = ?"
        p_params: List[Any] = [user_id, doctor_id]
        if from_date.strip():
            pq += " AND payment_date >= ?"
            p_params.append(from_date.strip())
        if to_date.strip():
            pq += " AND payment_date <= ?"
            p_params.append(to_date.strip())
        pq += " ORDER BY payment_date DESC, id DESC"
        payouts = conn.fetchall(pq, p_params)

        total_gross = round(sum(float(r.get("gross_amount") or 0) for r in reports), 2)
        total_discount = round(sum(float(r.get("discount_amount") or 0) for r in reports), 2)
        total_net = round(sum(float(r.get("net_amount") or 0) for r in reports), 2)
        total_paid = round(sum(float(r.get("paid_amount") or 0) for r in reports), 2)
        total_due = round(sum(float(r.get("due_amount") or 0) for r in reports), 2)
        total_commission = round(sum(float(r.get("commission_amount") or 0) for r in reports), 2)
        total_payouts = round(sum(float(p.get("amount") or 0) for p in payouts), 2)

        return {
            "doctor": doc,
            "reports": reports,
            "payouts": payouts,
            "summary": {
                "total_patients": len(reports),
                "total_gross": total_gross,
                "total_discount": total_discount,
                "total_net": total_net,
                "total_paid": total_paid,
                "total_due": total_due,
                "total_commission": total_commission,
                "total_payouts": total_payouts,
                "balance_payable": round(total_commission - total_payouts, 2),
            },
        }


def record_doctor_payout(user_id: int, doctor_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
    amount = round(float(data.get("amount") or 0), 2)
    if amount <= 0:
        raise ValueError("Payout amount must be greater than 0")
    with db_session() as conn:
        doc = conn.fetchone("SELECT id FROM doctors WHERE id = ? AND user_id = ?", (doctor_id, user_id))
        if not doc:
            raise ValueError("Doctor not found")
        pid = conn.insert(
            """
            INSERT INTO doctor_payouts (user_id, doctor_id, amount, payment_date, payment_mode, notes, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                doctor_id,
                amount,
                (data.get("payment_date") or today_iso()).strip(),
                (data.get("payment_mode") or "CASH").strip().upper(),
                (data.get("notes") or "").strip(),
                now_iso(),
            ),
        )
        return conn.fetchone("SELECT * FROM doctor_payouts WHERE id = ?", (pid,)) or {}


# ==================== TEST MASTER (PER USER) ====================

def list_panels(user_id: int, include_inactive: bool = False) -> List[Dict[str, Any]]:
    with db_session() as conn:
        where = "WHERE user_id = ?" if include_inactive else "WHERE user_id = ? AND is_active = 1"
        panels = conn.fetchall(f"SELECT * FROM test_panels {where} ORDER BY sort_order, id", (user_id,))
        if not panels:
            return []

        all_params = conn.fetchall(
            """
            SELECT tp.*
            FROM test_parameters tp
            JOIN test_panels pl ON pl.id = tp.panel_id
            WHERE pl.user_id = ? AND tp.is_active = 1
            ORDER BY tp.sort_order, tp.id
            """,
            (user_id,),
        )
        all_ranges = conn.fetchall(
            """
            SELECT rr.*
            FROM reference_ranges rr
            JOIN test_parameters tp ON tp.id = rr.parameter_id
            JOIN test_panels pl ON pl.id = tp.panel_id
            WHERE pl.user_id = ? AND tp.is_active = 1
            ORDER BY rr.id
            """,
            (user_id,),
        )

        ranges_by_param: Dict[int, List[Dict[str, Any]]] = {}
        for rr in all_ranges:
            ranges_by_param.setdefault(int(rr["parameter_id"]), []).append(rr)

        params_by_panel: Dict[int, List[Dict[str, Any]]] = {}
        for param in all_params:
            try:
                param["options"] = json.loads(param.get("options_json") or "[]")
            except Exception:
                param["options"] = []
            param["reference_ranges"] = ranges_by_param.get(int(param["id"]), [])
            params_by_panel.setdefault(int(param["panel_id"]), []).append(param)

        for panel in panels:
            try:
                panel["narrative_template"] = json.loads(panel.get("narrative_template_json") or "{}")
            except Exception:
                panel["narrative_template"] = {}
            panel["parameters"] = params_by_panel.get(int(panel["id"]), [])
        return panels


def create_panel(user_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
    with db_session() as conn:
        code = data["code"].strip().upper()
        panel_id = conn.insert(
            """
            INSERT INTO test_panels (
                user_id, code, short_name, name, category, panel_type, price, has_specimen_line,
                default_specimen, default_method, has_interpretation, interpretation_template,
                narrative_template_json, comments_text, end_of_report_text, show_unit_column,
                page_break_before, sort_order, is_active
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
            """,
            (
                user_id,
                code,
                (data.get("short_name") or code).strip().upper(),
                data["name"].strip(),
                data.get("category", "General").strip(),
                (data.get("panel_type") or "STANDARD").strip().upper(),
                float(data.get("price", 0.0)),
                int(bool(data.get("has_specimen_line", False))),
                data.get("default_specimen", "").strip(),
                data.get("default_method", "").strip(),
                int(bool(data.get("has_interpretation", False))),
                data.get("interpretation_template", "").strip(),
                json.dumps(data.get("narrative_template") or {}),
                data.get("comments_text", "").strip(),
                data.get("end_of_report_text", "").strip(),
                int(bool(data.get("show_unit_column", True))),
                int(bool(data.get("page_break_before", False))),
                int(data.get("sort_order", 100)),
            ),
        )
        for idx, p in enumerate(data.get("parameters", []), start=1):
            _upsert_parameter_conn(conn, panel_id, p, default_sort=idx * 10)
    return next(p for p in list_panels(user_id, include_inactive=True) if p["id"] == panel_id)


def update_panel(user_id: int, panel_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
    with db_session() as conn:
        code = data["code"].strip().upper()
        conn.execute(
            """
            UPDATE test_panels SET
                code = ?, short_name = ?, name = ?, category = ?, panel_type = ?, price = ?,
                has_specimen_line = ?, default_specimen = ?, default_method = ?,
                has_interpretation = ?, interpretation_template = ?, narrative_template_json = ?,
                comments_text = ?, end_of_report_text = ?, show_unit_column = ?, page_break_before = ?,
                sort_order = ?
            WHERE id = ? AND user_id = ?
            """,
            (
                code,
                (data.get("short_name") or code).strip().upper(),
                data["name"].strip(),
                data.get("category", "General").strip(),
                (data.get("panel_type") or "STANDARD").strip().upper(),
                float(data.get("price", 0.0)),
                int(bool(data.get("has_specimen_line", False))),
                data.get("default_specimen", "").strip(),
                data.get("default_method", "").strip(),
                int(bool(data.get("has_interpretation", False))),
                data.get("interpretation_template", "").strip(),
                json.dumps(data.get("narrative_template") or {}),
                data.get("comments_text", "").strip(),
                data.get("end_of_report_text", "").strip(),
                int(bool(data.get("show_unit_column", True))),
                int(bool(data.get("page_break_before", False))),
                int(data.get("sort_order", 100)),
                panel_id,
                user_id,
            ),
        )
    return next(p for p in list_panels(user_id, include_inactive=True) if p["id"] == panel_id)


def batch_update_panels_order_short(user_id: int, items: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Update Test Order Position, Short Name, and Price in bulk (Test Order Arrange & Set Short Name)."""
    updated = 0
    with db_session() as conn:
        for item in items:
            pid = int(item.get("id") or 0)
            if not pid:
                continue
            fields: List[str] = []
            vals: List[Any] = []
            if "sort_order" in item and item["sort_order"] not in (None, ""):
                fields.append("sort_order = ?")
                vals.append(int(item["sort_order"]))
            if "short_name" in item and item["short_name"] is not None:
                fields.append("short_name = ?")
                vals.append(str(item["short_name"]).strip().upper())
            if "price" in item and item["price"] not in (None, ""):
                fields.append("price = ?")
                vals.append(round(float(item["price"]), 2))
            if fields:
                vals.extend([pid, user_id])
                conn.execute(f"UPDATE test_panels SET {', '.join(fields)} WHERE id = ? AND user_id = ?", vals)
                updated += 1
    return {"ok": True, "updated": updated}


# ==================== COMPANY RATE CARDS & MICROBIOLOGY MASTER ====================

def list_companies_with_prices(user_id: int) -> List[Dict[str, Any]]:
    with db_session() as conn:
        companies = conn.fetchall(
            "SELECT * FROM company_rate_cards WHERE user_id = ? AND is_active = 1 ORDER BY is_default DESC, id",
            (user_id,),
        )
        all_cp = conn.fetchall(
            "SELECT company_id, panel_id, custom_price FROM company_panel_prices WHERE user_id = ?",
            (user_id,),
        )
        price_map: Dict[int, Dict[str, float]] = {}
        for row in all_cp:
            price_map.setdefault(int(row["company_id"]), {})[str(row["panel_id"])] = float(row["custom_price"])
        for c in companies:
            c["panel_prices"] = price_map.get(int(c["id"]), {})
        return companies


def upsert_company(user_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
    code = (data.get("code") or "").strip().upper()
    name = (data.get("name") or "").strip()
    if not code or not name:
        raise ValueError("Company code and name are required")
    disc = round(float(data.get("discount_percent") or 0.0), 2)
    is_def = 1 if data.get("is_default") else 0
    with db_session() as conn:
        if is_def:
            conn.execute("UPDATE company_rate_cards SET is_default = 0 WHERE user_id = ?", (user_id,))
        cid = data.get("id")
        if cid:
            conn.execute(
                """
                UPDATE company_rate_cards
                SET code = ?, name = ?, discount_percent = ?, is_default = ?, is_active = 1
                WHERE id = ? AND user_id = ?
                """,
                (code, name, disc, is_def, int(cid), user_id),
            )
            company_id = int(cid)
        else:
            existing = conn.fetchone("SELECT id FROM company_rate_cards WHERE user_id = ? AND code = ?", (user_id, code))
            if existing:
                company_id = int(existing["id"])
                conn.execute(
                    "UPDATE company_rate_cards SET name = ?, discount_percent = ?, is_default = ?, is_active = 1 WHERE id = ?",
                    (name, disc, is_def, company_id),
                )
            else:
                company_id = conn.insert(
                    """
                    INSERT INTO company_rate_cards (user_id, code, name, discount_percent, is_default, is_active)
                    VALUES (?, ?, ?, ?, ?, 1)
                    """,
                    (user_id, code, name, disc, is_def),
                )
        if "panel_prices" in data and isinstance(data["panel_prices"], dict):
            _save_company_panel_prices_conn(conn, user_id, company_id, data["panel_prices"])
    return next(c for c in list_companies_with_prices(user_id) if c["id"] == company_id)


def _save_company_panel_prices_conn(conn: DBWrapper, user_id: int, company_id: int, panel_prices: Dict[Any, Any]) -> None:
    conn.execute("DELETE FROM company_panel_prices WHERE user_id = ? AND company_id = ?", (user_id, company_id))
    for pid_raw, price_raw in panel_prices.items():
        if price_raw in (None, ""):
            continue
        conn.execute(
            """
            INSERT INTO company_panel_prices (user_id, company_id, panel_id, custom_price)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, company_id, int(pid_raw), round(float(price_raw), 2)),
        )


def set_company_panel_prices(user_id: int, company_id: int, panel_prices: Dict[Any, Any]) -> Dict[str, Any]:
    with db_session() as conn:
        own = conn.fetchone("SELECT id FROM company_rate_cards WHERE id = ? AND user_id = ?", (company_id, user_id))
        if not own:
            raise ValueError("Company rate card not found")
        _save_company_panel_prices_conn(conn, user_id, company_id, panel_prices)
    return next(c for c in list_companies_with_prices(user_id) if c["id"] == company_id)


def delete_company(user_id: int, company_id: int) -> None:
    with db_session() as conn:
        conn.execute("UPDATE company_rate_cards SET is_active = 0 WHERE id = ? AND user_id = ?", (company_id, user_id))


def list_microbiology_items(user_id: int, item_type: str = "") -> List[Dict[str, Any]]:
    with db_session() as conn:
        if item_type.strip():
            return conn.fetchall(
                "SELECT * FROM microbiology_items WHERE user_id = ? AND item_type = ? AND is_active = 1 ORDER BY sort_order, name",
                (user_id, item_type.strip().upper()),
            )
        return conn.fetchall(
            "SELECT * FROM microbiology_items WHERE user_id = ? AND is_active = 1 ORDER BY item_type, sort_order, name",
            (user_id,),
        )


def upsert_microbiology_item(user_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
    itype = (data.get("item_type") or "ORGANISM").strip().upper()
    name = (data.get("name") or "").strip()
    if not name:
        raise ValueError("Item name is required")
    code = (data.get("code") or "").strip().upper()
    sorto = int(data.get("sort_order") or 100)
    with db_session() as conn:
        mid = data.get("id")
        if mid:
            conn.execute(
                "UPDATE microbiology_items SET item_type = ?, name = ?, code = ?, sort_order = ?, is_active = 1 WHERE id = ? AND user_id = ?",
                (itype, name, code, sorto, int(mid), user_id),
            )
            return conn.fetchone("SELECT * FROM microbiology_items WHERE id = ?", (int(mid),)) or {}
        existing = conn.fetchone(
            "SELECT id FROM microbiology_items WHERE user_id = ? AND item_type = ? AND name = ?",
            (user_id, itype, name),
        )
        if existing:
            conn.execute("UPDATE microbiology_items SET code = ?, sort_order = ?, is_active = 1 WHERE id = ?", (code, sorto, existing["id"]))
            return conn.fetchone("SELECT * FROM microbiology_items WHERE id = ?", (existing["id"],)) or {}
        nid = conn.insert(
            "INSERT INTO microbiology_items (user_id, item_type, name, code, sort_order, is_active) VALUES (?, ?, ?, ?, ?, 1)",
            (user_id, itype, name, code, sorto),
        )
        return conn.fetchone("SELECT * FROM microbiology_items WHERE id = ?", (nid,)) or {}


def delete_microbiology_item(user_id: int, item_id: int) -> None:
    with db_session() as conn:
        conn.execute("UPDATE microbiology_items SET is_active = 0 WHERE id = ? AND user_id = ?", (item_id, user_id))


def _upsert_parameter_conn(
    conn: DBWrapper, panel_id: int, p: Dict[str, Any], default_sort: int = 100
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
        param_id = conn.insert(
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


def add_or_update_parameter(user_id: int, panel_id: int, p: Dict[str, Any]) -> Dict[str, Any]:
    with db_session() as conn:
        own = conn.fetchone("SELECT id FROM test_panels WHERE id = ? AND user_id = ?", (panel_id, user_id))
        if not own:
            raise ValueError("Panel not found")
        _upsert_parameter_conn(conn, panel_id, p)
    return next(pl for pl in list_panels(user_id, include_inactive=True) if pl["id"] == panel_id)


def delete_parameter(user_id: int, param_id: int) -> None:
    with db_session() as conn:
        conn.execute(
            """
            UPDATE test_parameters SET is_active = 0
            WHERE id = ? AND panel_id IN (SELECT id FROM test_panels WHERE user_id = ?)
            """,
            (param_id, user_id),
        )


def delete_panel(user_id: int, panel_id: int) -> None:
    with db_session() as conn:
        conn.execute("UPDATE test_panels SET is_active = 0 WHERE id = ? AND user_id = ?", (panel_id, user_id))


# ==================== PATIENT REPORTS, BILLING & COMMISSION ====================

def _hydrate_report(conn: DBWrapper, row: Dict[str, Any]) -> Dict[str, Any]:
    rep = dict(row)
    panels = conn.fetchall(
        """
        SELECT rp.*, tp.short_name, tp.panel_type, tp.has_specimen_line, tp.has_interpretation,
               tp.show_unit_column, tp.end_of_report_text
        FROM report_panels rp
        JOIN test_panels tp ON tp.id = rp.panel_id
        WHERE rp.report_id = ?
        ORDER BY rp.page_group, rp.sort_order, rp.id
        """,
        (rep["id"],),
    )
    for rp in panels:
        try:
            rp["culture_data"] = json.loads(rp.get("culture_data_json") or "{}")
        except Exception:
            rp["culture_data"] = {}
        try:
            rp["narrative_data"] = json.loads(rp.get("narrative_data_json") or "{}")
        except Exception:
            rp["narrative_data"] = {}
        rp["panel_type"] = (rp.get("panel_type_snapshot") or rp.get("panel_type") or "STANDARD").upper()
        results = []
        for rr in conn.fetchall(
            """
            SELECT rr.*, tp.input_type, tp.options_json, tp.formula, tp.decimal_places, tp.pad_zero
            FROM report_results rr
            LEFT JOIN test_parameters tp ON tp.id = rr.parameter_id
            WHERE rr.report_panel_id = ?
            ORDER BY rr.sort_order, rr.id
            """,
            (rp["id"],),
        ):
            d = dict(rr)
            try:
                d["options"] = json.loads(d.get("options_json") or "[]")
            except Exception:
                d["options"] = []
            results.append(d)
        rp["results"] = results
    rep["panels"] = panels
    return rep


def list_reports(
    user_id: int,
    search: str = "",
    status: str = "",
    from_date: str = "",
    to_date: str = "",
    payment_mode: str = "",
    doctor_id: Optional[int] = None,
    company_id: Optional[int] = None,
    created_by_username: str = "",
    panel_type: str = "",
) -> List[Dict[str, Any]]:
    with db_session() as conn:
        query = "SELECT * FROM patients_reports WHERE user_id = ?"
        params: List[Any] = [user_id]
        if search.strip():
            like = f"%{search.strip()}%"
            query += " AND (lab_no LIKE ? OR patient_name LIKE ? OR ref_doctor LIKE ? OR phone LIKE ? OR company_name LIKE ?)"
            params.extend([like, like, like, like, like])
        if status.strip():
            query += " AND status = ?"
            params.append(status.strip().upper())
        if from_date.strip():
            query += " AND report_date_iso >= ?"
            params.append(from_date.strip())
        if to_date.strip():
            query += " AND report_date_iso <= ?"
            params.append(to_date.strip())
        if payment_mode.strip():
            query += " AND payment_mode = ?"
            params.append(payment_mode.strip().upper())
        if doctor_id:
            query += " AND doctor_id = ?"
            params.append(int(doctor_id))
        if company_id:
            query += " AND company_id = ?"
            params.append(int(company_id))
        if created_by_username.strip():
            query += " AND LOWER(created_by_username) = ?"
            params.append(created_by_username.strip().lower())
        if panel_type.strip():
            query += """
                AND id IN (
                    SELECT rp.report_id FROM report_panels rp
                    JOIN test_panels tp ON tp.id = rp.panel_id
                    WHERE rp.panel_type_snapshot = ? OR tp.panel_type = ?
                )
            """
            pt = panel_type.strip().upper()
            params.extend([pt, pt])
        query += " ORDER BY id DESC LIMIT 500"
        rows = conn.fetchall(query, params)
        if not rows:
            return []

        rep_ids = [int(r["id"]) for r in rows]
        ph = ",".join("?" for _ in rep_ids)
        rp_rows = conn.fetchall(
            f"""
            SELECT report_id, panel_name_snapshot, price_snapshot, panel_type_snapshot
            FROM report_panels
            WHERE report_id IN ({ph})
            ORDER BY sort_order, id
            """,
            rep_ids,
        )
        names_by_rep: Dict[int, List[str]] = {}
        types_by_rep: Dict[int, List[str]] = {}
        for pr in rp_rows:
            rid = int(pr["report_id"])
            names_by_rep.setdefault(rid, []).append(pr["panel_name_snapshot"])
            types_by_rep.setdefault(rid, []).append((pr.get("panel_type_snapshot") or "STANDARD").upper())

        for d in rows:
            rid = int(d["id"])
            d["panel_names"] = names_by_rep.get(rid, [])
            d["panel_types"] = types_by_rep.get(rid, [])
        return rows


def get_report(user_id: int, report_id: int) -> Optional[Dict[str, Any]]:
    with db_session() as conn:
        row = conn.fetchone("SELECT * FROM patients_reports WHERE id = ? AND user_id = ?", (report_id, user_id))
        if not row:
            return None
        return _hydrate_report(conn, row)


def get_report_by_lab_no(user_id: int, lab_no: str) -> Optional[Dict[str, Any]]:
    with db_session() as conn:
        row = conn.fetchone("SELECT * FROM patients_reports WHERE user_id = ? AND lab_no = ?", (user_id, lab_no.strip()))
        if not row:
            return None
        return _hydrate_report(conn, row)


def _evaluate_panel_results_conn(
    conn: DBWrapper,
    report_id: int,
    sex: str,
    age_years: float,
    recompute_formulas: bool = False,
) -> None:
    values_by_code: Dict[str, str] = {}
    all_rows = conn.fetchall(
        """
        SELECT rr.*, tp.formula, tp.decimal_places, tp.pad_zero, tp.show_normal_range
        FROM report_results rr
        JOIN report_panels rp ON rp.id = rr.report_panel_id
        LEFT JOIN test_parameters tp ON tp.id = rr.parameter_id
        WHERE rp.report_id = ?
        """,
        (report_id,),
    )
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
            ranges = conn.fetchall(
                "SELECT * FROM reference_ranges WHERE parameter_id = ?", (row["parameter_id"],)
            )
            picked = pick_reference_range(ranges, sex, age_years)
            if picked:
                norm_text = picked["display_text"] if row["show_normal_range"] in (1, None) else ""
                is_abn, flag = evaluate_result(val, picked)
        conn.execute(
            """
            UPDATE report_results
            SET result_value = ?, normal_range_text = ?, is_abnormal = ?, abnormal_flag = ?
            WHERE id = ?
            """,
            (val, norm_text, 1 if is_abn else 0, flag, row["id"]),
        )


def _resolve_company_panel_price_conn(
    conn: DBWrapper, user_id: int, company_id: Optional[int], panel_row: Dict[str, Any]
) -> float:
    base_price = float(panel_row.get("price") or 0.0)
    if not company_id:
        return base_price
    cp = conn.fetchone(
        "SELECT custom_price FROM company_panel_prices WHERE user_id = ? AND company_id = ? AND panel_id = ?",
        (user_id, int(company_id), int(panel_row["id"])),
    )
    if cp is not None:
        return round(float(cp["custom_price"]), 2)
    comp = conn.fetchone(
        "SELECT discount_percent FROM company_rate_cards WHERE id = ? AND user_id = ?",
        (int(company_id), user_id),
    )
    if comp and float(comp.get("discount_percent") or 0.0) > 0:
        disc = float(comp["discount_percent"])
        return round(max(0.0, base_price * (1.0 - disc / 100.0)), 2)
    return base_price


def _add_panel_to_report_conn(
    conn: DBWrapper,
    user_id: int,
    report_id: int,
    panel_id: int,
    sex: str,
    age_years: float,
    page_group: Optional[int] = None,
    sort_order: int = 100,
    custom_price: Optional[float] = None,
    company_id: Optional[int] = None,
) -> int:
    p_row = conn.fetchone("SELECT * FROM test_panels WHERE id = ? AND user_id = ?", (panel_id, user_id))
    if not p_row:
        raise ValueError(f"Panel {panel_id} not found")
    pg = page_group if page_group is not None else (2 if p_row["page_break_before"] else 1)
    if custom_price not in (None, ""):
        price_val = round(float(custom_price), 2)
    else:
        price_val = _resolve_company_panel_price_conn(conn, user_id, company_id, p_row)

    ptype = (p_row.get("panel_type") or "STANDARD").upper()
    culture_default: Dict[str, Any] = {}
    if ptype == "CULTURE":
        culture_default = {
            "specimen": p_row.get("default_specimen") or "Clinical Specimen",
            "gram_stain": "Occasional pus cells seen.",
            "colony_count": "> 1,00,000 CFU/ml (Significant Bacteriuria)",
            "organism": "No pathogenic organism isolated after 48 hrs incubation",
            "growth_notes": "",
            "antibiotics": [],
        }

    narrative_default_str = p_row.get("narrative_template_json") or "{}"
    if ptype in ("HISTOPATHOLOGY", "NARRATIVE") and narrative_default_str in ("", "{}"):
        narrative_default_str = json.dumps({
            "specimen": p_row.get("default_specimen") or "",
            "clinical_history": "",
            "gross": "",
            "microscopic": "",
            "impression": p_row.get("interpretation_template") or "",
            "notes": p_row.get("comments_text") or "",
        })

    rp_id = conn.insert(
        """
        INSERT INTO report_panels (
            report_id, panel_id, panel_name_snapshot, panel_type_snapshot, price_snapshot,
            specimen, method, interpretation, comments, culture_data_json, narrative_data_json,
            reported_at, page_group, sort_order
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            report_id,
            panel_id,
            p_row["name"],
            ptype,
            price_val,
            p_row["default_specimen"],
            p_row["default_method"],
            p_row["interpretation_template"],
            p_row["comments_text"],
            json.dumps(culture_default),
            narrative_default_str,
            now_display(),
            pg,
            sort_order,
        ),
    )
    params = conn.fetchall(
        "SELECT * FROM test_parameters WHERE panel_id = ? AND is_active = 1 ORDER BY sort_order, id",
        (panel_id,),
    )
    for param in params:
        ranges = conn.fetchall("SELECT * FROM reference_ranges WHERE parameter_id = ?", (param["id"],))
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


def _resolve_doctor_conn(
    conn: DBWrapper, user_id: int, doctor_id: Optional[int], ref_doctor: str
) -> tuple[Optional[int], str, float, str]:
    """Return (doctor_id, ref_doctor_name, default_comm_val, comm_type)."""
    doc_row = None
    if doctor_id:
        doc_row = conn.fetchone("SELECT * FROM doctors WHERE id = ? AND user_id = ?", (int(doctor_id), user_id))
    clean_name = (ref_doctor or "").strip().upper()
    if not doc_row and clean_name:
        doc_row = conn.fetchone("SELECT * FROM doctors WHERE user_id = ? AND name = ?", (user_id, clean_name))
        if not doc_row:
            new_doc_id = conn.insert(
                "INSERT INTO doctors (user_id, name, commission_percent, commission_type, is_active) VALUES (?, ?, ?, 'PERCENT', 1)",
                (user_id, clean_name, 0.0 if clean_name == "SELF" else 20.0),
            )
            doc_row = conn.fetchone("SELECT * FROM doctors WHERE id = ?", (new_doc_id,))

    if doc_row:
        return (
            int(doc_row["id"]),
            doc_row["name"],
            float(doc_row.get("commission_percent") or 0.0),
            (doc_row.get("commission_type") or "PERCENT").upper(),
        )
    return None, (clean_name or "SELF"), 0.0, "PERCENT"


def _compute_billing_conn(
    conn: DBWrapper,
    report_id: int,
    *,
    discount_amount: float,
    paid_amount: Optional[float],
    commission_percent: float,
    commission_type: str,
    payment_mode: str,
) -> Dict[str, Any]:
    gross = float(
        conn.fetchscalar(
            "SELECT COALESCE(SUM(price_snapshot), 0) FROM report_panels WHERE report_id = ?",
            (report_id,),
            0.0,
        )
        or 0.0
    )
    gross = round(gross, 2)
    disc = round(max(0.0, min(gross, float(discount_amount or 0.0))), 2)
    net = round(max(0.0, gross - disc), 2)
    paid = net if paid_amount is None else round(max(0.0, float(paid_amount)), 2)
    due = round(max(0.0, net - paid), 2)

    comm_pct = round(max(0.0, float(commission_percent or 0.0)), 2)
    if commission_type == "FIXED":
        comm_amt = round(comm_pct if net > 0 else 0.0, 2)
    else:
        comm_amt = round((net * comm_pct) / 100.0, 2)

    mode = (payment_mode or ("DUE" if due > 0 and paid == 0 else "CASH")).strip().upper()
    return {
        "gross_amount": gross,
        "discount_amount": disc,
        "net_amount": net,
        "paid_amount": paid,
        "due_amount": due,
        "payment_mode": mode,
        "commission_percent": comm_pct,
        "commission_amount": comm_amt,
    }


def _resolve_company_conn(conn: DBWrapper, user_id: int, company_id: Optional[int], company_name: str) -> tuple[Optional[int], str]:
    c_row = None
    if company_id:
        c_row = conn.fetchone("SELECT id, name FROM company_rate_cards WHERE id = ? AND user_id = ?", (int(company_id), user_id))
    if not c_row and company_name.strip():
        c_row = conn.fetchone("SELECT id, name FROM company_rate_cards WHERE user_id = ? AND (code = ? OR name = ?)", (user_id, company_name.strip().upper(), company_name.strip()))
    if not c_row:
        c_row = conn.fetchone("SELECT id, name FROM company_rate_cards WHERE user_id = ? AND is_default = 1 ORDER BY id LIMIT 1", (user_id,))
    if c_row:
        return int(c_row["id"]), str(c_row["name"])
    return None, (company_name.strip() or "GENERAL")


def create_report(
    user_id: int,
    data: Dict[str, Any],
    *,
    actor_user_id: Optional[int] = None,
    actor_username: str = "",
) -> Dict[str, Any]:
    now = now_iso()
    with db_session() as conn:
        lab_no = (data.get("lab_no") or "").strip()
        if not lab_no:
            s_row = conn.fetchone("SELECT next_lab_no, lab_no_prefix FROM lab_settings WHERE user_id = ?", (user_id,))
            next_no = int(s_row["next_lab_no"]) if s_row else 1
            prefix = (s_row.get("lab_no_prefix") or "") if s_row else ""
            while conn.fetchone("SELECT 1 AS ok FROM patients_reports WHERE user_id = ? AND lab_no = ?", (user_id, f"{prefix}{next_no}")):
                next_no += 1
            lab_no = f"{prefix}{next_no}"
            conn.execute("UPDATE lab_settings SET next_lab_no = ? WHERE user_id = ?", (next_no + 1, user_id))

        sex = (data.get("sex") or "M").strip().upper()
        age_val = float(data.get("age_value") or 0)
        age_unit = (data.get("age_unit") or "YEAR").strip().upper()
        age_years = age_to_years(age_val, age_unit)

        doc_id, ref_doc_name, doc_comm_pct, doc_comm_type = _resolve_doctor_conn(
            conn, user_id, data.get("doctor_id"), data.get("ref_doctor", "SELF")
        )
        comm_pct = (
            float(data["commission_percent"])
            if data.get("commission_percent") not in (None, "")
            else doc_comm_pct
        )

        comp_id, comp_name = _resolve_company_conn(
            conn, user_id, data.get("company_id"), data.get("company_name", "GENERAL")
        )

        coll_date = data.get("collection_date") or today_display()
        rep_date = data.get("reported_date") or now_display()
        iso_date = display_to_iso_date(coll_date)

        report_id = conn.insert(
            """
            INSERT INTO patients_reports (
                user_id, lab_no, patient_name, age_value, age_unit, sex, phone, address,
                doctor_id, ref_doctor, collection_date, reported_date, report_date_iso,
                status, notes, company_id, company_name, created_by_user_id, created_by_username,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                lab_no,
                data["patient_name"].strip().upper(),
                age_val,
                age_unit,
                sex,
                data.get("phone", "").strip(),
                data.get("address", "").strip(),
                doc_id,
                ref_doc_name,
                coll_date,
                rep_date,
                iso_date,
                data.get("status", "PENDING"),
                data.get("notes", ""),
                comp_id,
                comp_name,
                actor_user_id or user_id,
                actor_username or data.get("created_by_username", ""),
                now,
                now,
            ),
        )

        panel_ids = data.get("panel_ids") or []
        raw_prices = data.get("panel_prices") or {}
        for idx, pid in enumerate(panel_ids, start=1):
            c_price = raw_prices.get(str(pid), raw_prices.get(pid))
            _add_panel_to_report_conn(
                conn,
                user_id,
                report_id,
                int(pid),
                sex,
                age_years,
                sort_order=idx * 10,
                custom_price=float(c_price) if c_price not in (None, "") else None,
                company_id=comp_id,
            )

        paid_raw = data.get("paid_amount")
        billing = _compute_billing_conn(
            conn,
            report_id,
            discount_amount=float(data.get("discount_amount") or 0.0),
            paid_amount=float(paid_raw) if paid_raw not in (None, "") else None,
            commission_percent=comm_pct,
            commission_type=doc_comm_type,
            payment_mode=data.get("payment_mode", "CASH"),
        )
        conn.execute(
            """
            UPDATE patients_reports SET
                gross_amount = ?, discount_amount = ?, net_amount = ?, paid_amount = ?, due_amount = ?,
                payment_mode = ?, commission_percent = ?, commission_amount = ?
            WHERE id = ?
            """,
            (
                billing["gross_amount"],
                billing["discount_amount"],
                billing["net_amount"],
                billing["paid_amount"],
                billing["due_amount"],
                billing["payment_mode"],
                billing["commission_percent"],
                billing["commission_amount"],
                report_id,
            ),
        )

        row = conn.fetchone("SELECT * FROM patients_reports WHERE id = ?", (report_id,))
        return _hydrate_report(conn, row)


def update_report(user_id: int, report_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
    now = now_iso()
    with db_session() as conn:
        existing = conn.fetchone("SELECT * FROM patients_reports WHERE id = ? AND user_id = ?", (report_id, user_id))
        if not existing:
            raise ValueError("Report not found")

        sex = (data.get("sex", existing["sex"]) or "M").strip().upper()
        age_val = float(data.get("age_value", existing["age_value"]))
        age_unit = (data.get("age_unit", existing["age_unit"]) or "YEAR").strip().upper()
        age_years = age_to_years(age_val, age_unit)

        doc_id, ref_doc_name, doc_comm_pct, doc_comm_type = _resolve_doctor_conn(
            conn,
            user_id,
            data.get("doctor_id", existing.get("doctor_id")),
            data.get("ref_doctor", existing["ref_doctor"]),
        )
        comm_pct = (
            float(data["commission_percent"])
            if data.get("commission_percent") not in (None, "")
            else (
                doc_comm_pct
                if data.get("doctor_id") != existing.get("doctor_id") or data.get("ref_doctor", existing["ref_doctor"]).upper() != existing["ref_doctor"].upper()
                else float(existing.get("commission_percent") or doc_comm_pct)
            )
        )

        comp_id, comp_name = _resolve_company_conn(
            conn,
            user_id,
            data.get("company_id", existing.get("company_id")),
            data.get("company_name", existing.get("company_name", "GENERAL")),
        )

        coll_date = data.get("collection_date", existing["collection_date"])
        iso_date = display_to_iso_date(coll_date)

        conn.execute(
            """
            UPDATE patients_reports SET
                lab_no = ?, patient_name = ?, age_value = ?, age_unit = ?, sex = ?,
                phone = ?, address = ?, doctor_id = ?, ref_doctor = ?, collection_date = ?,
                reported_date = ?, report_date_iso = ?, status = ?, notes = ?,
                company_id = ?, company_name = ?, updated_at = ?
            WHERE id = ? AND user_id = ?
            """,
            (
                (data.get("lab_no", existing["lab_no"]) or "").strip(),
                (data.get("patient_name", existing["patient_name"]) or "").strip().upper(),
                age_val,
                age_unit,
                sex,
                (data.get("phone", existing["phone"]) or "").strip(),
                (data.get("address", existing.get("address", "")) or "").strip(),
                doc_id,
                ref_doc_name,
                coll_date,
                data.get("reported_date", existing["reported_date"]),
                iso_date,
                data.get("status", existing["status"]),
                data.get("notes", existing["notes"]),
                comp_id,
                comp_name,
                now,
                report_id,
                user_id,
            ),
        )

        panels_changed = False
        raw_prices = data.get("panel_prices") or {}
        if "panel_ids" in data and data["panel_ids"] is not None:
            wanted = [int(x) for x in data["panel_ids"]]
            current_rows = conn.fetchall("SELECT id, panel_id FROM report_panels WHERE report_id = ?", (report_id,))
            current_map = {r["panel_id"]: r["id"] for r in current_rows}
            for curr_pid, rp_id in current_map.items():
                if curr_pid not in wanted:
                    conn.execute("DELETE FROM report_panels WHERE id = ?", (rp_id,))
                    panels_changed = True
            for idx, pid in enumerate(wanted, start=1):
                c_price = raw_prices.get(str(pid), raw_prices.get(pid))
                if pid not in current_map:
                    _add_panel_to_report_conn(
                        conn,
                        user_id,
                        report_id,
                        pid,
                        sex,
                        age_years,
                        sort_order=idx * 10,
                        custom_price=float(c_price) if c_price not in (None, "") else None,
                        company_id=comp_id,
                    )
                    panels_changed = True
                elif c_price not in (None, ""):
                    conn.execute(
                        "UPDATE report_panels SET price_snapshot = ? WHERE id = ?",
                        (round(float(c_price), 2), current_map[pid]),
                    )

        for p_upd in data.get("panels", []):
            rp_id = p_upd.get("id")
            if not rp_id:
                continue
            culture_json = json.dumps(p_upd["culture_data"]) if "culture_data" in p_upd else None
            narrative_json = json.dumps(p_upd["narrative_data"]) if "narrative_data" in p_upd else None
            price_override = p_upd.get("price_snapshot")
            update_cols = [
                "specimen = ?", "method = ?", "interpretation = ?",
                "comments = ?", "reported_at = ?", "page_group = ?",
            ]
            update_vals: List[Any] = [
                p_upd.get("specimen", ""),
                p_upd.get("method", ""),
                p_upd.get("interpretation", ""),
                p_upd.get("comments", ""),
                p_upd.get("reported_at", now_display()),
                int(p_upd.get("page_group", 1)),
            ]
            if price_override not in (None, ""):
                update_cols.append("price_snapshot = ?")
                update_vals.append(round(float(price_override), 2))
            if culture_json is not None:
                update_cols.append("culture_data_json = ?")
                update_vals.append(culture_json)
            if narrative_json is not None:
                update_cols.append("narrative_data_json = ?")
                update_vals.append(narrative_json)
            update_vals.extend([rp_id, report_id])
            conn.execute(
                f"UPDATE report_panels SET {', '.join(update_cols)} WHERE id = ? AND report_id = ?",
                update_vals,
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

        # Recompute billing & commission cleanly
        disc_val = float(data["discount_amount"]) if data.get("discount_amount") not in (None, "") else float(existing.get("discount_amount") or 0.0)
        if data.get("paid_amount") not in (None, ""):
            paid_val: Optional[float] = float(data["paid_amount"])
        elif panels_changed and float(existing.get("due_amount") or 0.0) == 0.0:
            paid_val = None  # Auto-adjust paid when fully paid and panels updated
        else:
            paid_val = float(existing.get("paid_amount") or 0.0)

        billing = _compute_billing_conn(
            conn,
            report_id,
            discount_amount=disc_val,
            paid_amount=paid_val,
            commission_percent=comm_pct,
            commission_type=doc_comm_type,
            payment_mode=data.get("payment_mode", existing.get("payment_mode", "CASH")),
        )
        conn.execute(
            """
            UPDATE patients_reports SET
                gross_amount = ?, discount_amount = ?, net_amount = ?, paid_amount = ?, due_amount = ?,
                payment_mode = ?, commission_percent = ?, commission_amount = ?
            WHERE id = ?
            """,
            (
                billing["gross_amount"],
                billing["discount_amount"],
                billing["net_amount"],
                billing["paid_amount"],
                billing["due_amount"],
                billing["payment_mode"],
                billing["commission_percent"],
                billing["commission_amount"],
                report_id,
            ),
        )

        _evaluate_panel_results_conn(
            conn,
            report_id,
            sex,
            age_years,
            recompute_formulas=bool(data.get("auto_calculate", False)),
        )

        row = conn.fetchone("SELECT * FROM patients_reports WHERE id = ?", (report_id,))
        return _hydrate_report(conn, row)


def collect_report_due(user_id: int, report_id: int, amount: float, payment_mode: str = "CASH") -> Dict[str, Any]:
    with db_session() as conn:
        rep = conn.fetchone("SELECT * FROM patients_reports WHERE id = ? AND user_id = ?", (report_id, user_id))
        if not rep:
            raise ValueError("Report not found")
        new_paid = round(float(rep.get("paid_amount") or 0.0) + max(0.0, float(amount)), 2)
        net = float(rep.get("net_amount") or 0.0)
        new_due = round(max(0.0, net - new_paid), 2)
        conn.execute(
            "UPDATE patients_reports SET paid_amount = ?, due_amount = ?, payment_mode = ?, updated_at = ? WHERE id = ?",
            (new_paid, new_due, payment_mode.strip().upper(), now_iso(), report_id),
        )
        return _hydrate_report(conn, conn.fetchone("SELECT * FROM patients_reports WHERE id = ?", (report_id,)) or {})


def delete_report(user_id: int, report_id: int) -> None:
    with db_session() as conn:
        conn.execute("DELETE FROM patients_reports WHERE id = ? AND user_id = ?", (report_id, user_id))


def get_billing_ledger(
    user_id: int, from_date: str = "", to_date: str = "", payment_mode: str = ""
) -> Dict[str, Any]:
    reports = list_reports(user_id, from_date=from_date, to_date=to_date, payment_mode=payment_mode)
    by_mode: Dict[str, float] = {"CASH": 0.0, "UPI": 0.0, "CARD": 0.0, "MIXED": 0.0, "DUE": 0.0}
    total_gross = 0.0
    total_discount = 0.0
    total_net = 0.0
    total_paid = 0.0
    total_due = 0.0
    total_commission = 0.0
    for r in reports:
        total_gross += float(r.get("gross_amount") or 0.0)
        total_discount += float(r.get("discount_amount") or 0.0)
        total_net += float(r.get("net_amount") or 0.0)
        total_paid += float(r.get("paid_amount") or 0.0)
        total_due += float(r.get("due_amount") or 0.0)
        total_commission += float(r.get("commission_amount") or 0.0)
        pm = (r.get("payment_mode") or "CASH").upper()
        by_mode[pm] = round(by_mode.get(pm, 0.0) + float(r.get("paid_amount") or 0.0), 2)

    return {
        "reports": reports,
        "summary": {
            "count": len(reports),
            "total_gross": round(total_gross, 2),
            "total_discount": round(total_discount, 2),
            "total_net": round(total_net, 2),
            "total_paid": round(total_paid, 2),
            "total_due": round(total_due, 2),
            "total_commission": round(total_commission, 2),
            "net_after_commission": round(total_net - total_commission, 2),
            "by_payment_mode": by_mode,
        },
    }


# ==================== MACHINE INGESTION (PER USER) ====================

def ingest_machine_payload(
    *,
    user_id: int,
    machine_id: Optional[int],
    machine_name: str,
    protocol: str,
    sample_id: str,
    raw_payload: str,
    parsed_results: Dict[str, str],
) -> Dict[str, Any]:
    now = now_iso()
    sid = (sample_id or "").strip()
    matched_report_id: Optional[int] = None
    applied_count = 0
    status = "UNMATCHED"
    error_message = ""

    with db_session() as conn:
        if sid:
            rep = conn.fetchone(
                "SELECT * FROM patients_reports WHERE user_id = ? AND lab_no = ?", (user_id, sid)
            )
            if rep:
                matched_report_id = int(rep["id"])
                sex = (rep["sex"] or "M").upper()
                age_years = age_to_years(float(rep["age_value"]), rep["age_unit"])

                code_to_param_id: Dict[str, int] = {}
                for m in conn.fetchall(
                    "SELECT machine_code, parameter_id FROM machine_param_mappings WHERE user_id = ? AND machine_id IS NULL",
                    (user_id,),
                ):
                    code_to_param_id[m["machine_code"].upper()] = int(m["parameter_id"])
                if machine_id:
                    for m in conn.fetchall(
                        "SELECT machine_code, parameter_id FROM machine_param_mappings WHERE user_id = ? AND machine_id = ?",
                        (user_id, machine_id),
                    ):
                        code_to_param_id[m["machine_code"].upper()] = int(m["parameter_id"])

                for tp in conn.fetchall(
                    """
                    SELECT tp.id, tp.code, tp.machine_code
                    FROM test_parameters tp
                    JOIN test_panels pl ON pl.id = tp.panel_id
                    WHERE pl.user_id = ? AND tp.is_active = 1
                    """,
                    (user_id,),
                ):
                    if tp["machine_code"]:
                        code_to_param_id.setdefault(tp["machine_code"].upper(), int(tp["id"]))
                    code_to_param_id.setdefault(tp["code"].upper(), int(tp["id"]))

                mapped_param_vals: Dict[int, str] = {}
                for mcode, val in parsed_results.items():
                    pid = code_to_param_id.get(mcode.strip().upper())
                    if pid:
                        mapped_param_vals[pid] = val

                if mapped_param_vals:
                    existing_rps = conn.fetchall(
                        "SELECT id, panel_id FROM report_panels WHERE report_id = ?", (matched_report_id,)
                    )
                    existing_panel_ids = {r["panel_id"] for r in existing_rps}
                    placeholders = ",".join("?" for _ in mapped_param_vals)
                    param_panel_rows = conn.fetchall(
                        f"SELECT id, panel_id FROM test_parameters WHERE id IN ({placeholders})",
                        list(mapped_param_vals.keys()),
                    )
                    for pp in param_panel_rows:
                        if pp["panel_id"] not in existing_panel_ids:
                            _add_panel_to_report_conn(conn, user_id, matched_report_id, pp["panel_id"], sex, age_years)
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
                        applied_count += cur.rowcount or 0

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

        log_id = conn.insert(
            """
            INSERT INTO machine_logs (
                user_id, machine_id, machine_name, protocol, sample_id, raw_payload,
                parsed_json, matched_report_id, status, error_message, received_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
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

    return {
        "log_id": log_id,
        "status": status,
        "sample_id": sid,
        "matched_report_id": matched_report_id,
        "applied_count": applied_count,
        "parsed_results": parsed_results,
        "error_message": error_message,
    }


def attach_machine_log_to_report(user_id: int, log_id: int, lab_no: str) -> Dict[str, Any]:
    with db_session() as conn:
        log = conn.fetchone("SELECT * FROM machine_logs WHERE id = ? AND user_id = ?", (log_id, user_id))
        if not log:
            raise ValueError("Machine log not found")
        parsed = json.loads(log["parsed_json"] or "{}")
    return ingest_machine_payload(
        user_id=user_id,
        machine_id=log["machine_id"],
        machine_name=log["machine_name"] or "Manual Attach",
        protocol=log["protocol"] or "MANUAL",
        sample_id=lab_no,
        raw_payload=log["raw_payload"],
        parsed_results=parsed,
    )


# ==================== FULL BACKUP & RESTORE (PER USER) ====================

def export_user_backup(user_id: int) -> Dict[str, Any]:
    with db_session() as conn:
        settings = conn.fetchone("SELECT * FROM lab_settings WHERE user_id = ?", (user_id,)) or {}
        doctors = conn.fetchall("SELECT * FROM doctors WHERE user_id = ?", (user_id,))
        payouts = conn.fetchall("SELECT * FROM doctor_payouts WHERE user_id = ?", (user_id,))
        panels = list_panels(user_id, include_inactive=True)
        reports = [
            _hydrate_report(conn, r)
            for r in conn.fetchall("SELECT * FROM patients_reports WHERE user_id = ? ORDER BY id", (user_id,))
        ]
    return {
        "version": 2,
        "exported_at": now_iso(),
        "settings": settings,
        "doctors": doctors,
        "doctor_payouts": payouts,
        "panels": panels,
        "reports": reports,
    }


def import_user_backup(user_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
    """Restore settings, doctors, and reports safely for a user."""
    if payload.get("settings"):
        update_settings(user_id, payload["settings"])

    restored_doctors = 0
    restored_reports = 0
    with db_session() as conn:
        old_doc_to_new: Dict[int, int] = {}
        for d in payload.get("doctors", []):
            name = (d.get("name") or "").strip().upper()
            if not name:
                continue
            existing = conn.fetchone("SELECT id FROM doctors WHERE user_id = ? AND name = ?", (user_id, name))
            if existing:
                old_doc_to_new[int(d["id"])] = int(existing["id"])
            else:
                nid = conn.insert(
                    """
                    INSERT INTO doctors (user_id, name, qualification, phone, hospital, commission_percent, commission_type, is_active)
                    VALUES (?, ?, ?, ?, ?, ?, ?, 1)
                    """,
                    (user_id, name, d.get("qualification", ""), d.get("phone", ""), d.get("hospital", ""), float(d.get("commission_percent", 20.0)), d.get("commission_type", "PERCENT")),
                )
                old_doc_to_new[int(d["id"])] = nid
                restored_doctors += 1

        # Map panel code -> local panel_id
        local_panels = {
            p["code"]: p
            for p in conn.fetchall("SELECT * FROM test_panels WHERE user_id = ?", (user_id,))
        }
        for r in payload.get("reports", []):
            lab_no = str(r.get("lab_no") or "").strip()
            if not lab_no:
                continue
            if conn.fetchone("SELECT id FROM patients_reports WHERE user_id = ? AND lab_no = ?", (user_id, lab_no)):
                continue
            new_doc_id = old_doc_to_new.get(r.get("doctor_id")) if r.get("doctor_id") else None
            rep_id = conn.insert(
                """
                INSERT INTO patients_reports (
                    user_id, lab_no, patient_name, age_value, age_unit, sex, phone, address,
                    doctor_id, ref_doctor, collection_date, reported_date, report_date_iso,
                    status, gross_amount, discount_amount, net_amount, paid_amount, due_amount,
                    payment_mode, commission_percent, commission_amount, notes, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id, lab_no, r.get("patient_name", ""), r.get("age_value", 0), r.get("age_unit", "YEAR"),
                    r.get("sex", "M"), r.get("phone", ""), r.get("address", ""), new_doc_id,
                    r.get("ref_doctor", "SELF"), r.get("collection_date", today_display()),
                    r.get("reported_date", now_display()), r.get("report_date_iso") or today_iso(),
                    r.get("status", "PENDING"), float(r.get("gross_amount", 0)), float(r.get("discount_amount", 0)),
                    float(r.get("net_amount", 0)), float(r.get("paid_amount", 0)), float(r.get("due_amount", 0)),
                    r.get("payment_mode", "CASH"), float(r.get("commission_percent", 0)),
                    float(r.get("commission_amount", 0)), r.get("notes", ""),
                    r.get("created_at", now_iso()), now_iso(),
                ),
            )
            for rp in r.get("panels", []):
                # Match by panel name or code
                matched_p = next(
                    (lp for lp in local_panels.values() if lp["name"] == rp.get("panel_name_snapshot")),
                    None,
                )
                if not matched_p:
                    continue
                new_rp_id = conn.insert(
                    """
                    INSERT INTO report_panels (
                        report_id, panel_id, panel_name_snapshot, panel_type_snapshot, price_snapshot,
                        specimen, method, interpretation, comments, culture_data_json, narrative_data_json,
                        reported_at, page_group, sort_order
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        rep_id, matched_p["id"], rp.get("panel_name_snapshot", matched_p["name"]),
                        rp.get("panel_type_snapshot", matched_p.get("panel_type", "STANDARD")),
                        float(rp.get("price_snapshot", matched_p["price"])), rp.get("specimen", ""),
                        rp.get("method", ""), rp.get("interpretation", ""), rp.get("comments", ""),
                        rp.get("culture_data_json", json.dumps(rp.get("culture_data") or {})),
                        rp.get("narrative_data_json", json.dumps(rp.get("narrative_data") or {})),
                        rp.get("reported_at", ""), int(rp.get("page_group", 1)), int(rp.get("sort_order", 100)),
                    ),
                )
                local_params = {
                    tp["code"]: tp["id"]
                    for tp in conn.fetchall("SELECT id, code FROM test_parameters WHERE panel_id = ?", (matched_p["id"],))
                }
                for rr in rp.get("results", []):
                    conn.execute(
                        """
                        INSERT INTO report_results (
                            report_panel_id, parameter_id, parameter_code, parameter_name, group_header,
                            result_value, unit, normal_range_text, is_abnormal, abnormal_flag,
                            source, machine_name, sort_order
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            new_rp_id, local_params.get(rr.get("parameter_code")),
                            rr.get("parameter_code", ""), rr.get("parameter_name", ""),
                            rr.get("group_header", ""), rr.get("result_value", ""),
                            rr.get("unit", ""), rr.get("normal_range_text", ""),
                            int(rr.get("is_abnormal", 0)), rr.get("abnormal_flag", ""),
                            rr.get("source", "MANUAL"), rr.get("machine_name", ""),
                            int(rr.get("sort_order", 100)),
                        ),
                    )
            restored_reports += 1

    return {"ok": True, "restored_doctors": restored_doctors, "restored_reports": restored_reports}


# ==================== MIS REPORTS & UTILITIES ====================

def get_mis_report_data(
    user_id: int,
    report_type: str,
    *,
    from_date: str = "",
    to_date: str = "",
    doctor_id: Optional[int] = None,
    company_id: Optional[int] = None,
    username: str = "",
    search: str = "",
    status: str = "",
) -> Dict[str, Any]:
    rtype = (report_type or "date_collection").strip().lower()
    with db_session() as conn:
        base_where = "WHERE pr.user_id = ?"
        base_params: List[Any] = [user_id]
        if from_date.strip():
            base_where += " AND pr.report_date_iso >= ?"
            base_params.append(from_date.strip())
        if to_date.strip():
            base_where += " AND pr.report_date_iso <= ?"
            base_params.append(to_date.strip())
        if doctor_id:
            base_where += " AND pr.doctor_id = ?"
            base_params.append(int(doctor_id))
        if company_id:
            base_where += " AND pr.company_id = ?"
            base_params.append(int(company_id))
        if username.strip():
            base_where += " AND LOWER(pr.created_by_username) = ?"
            base_params.append(username.strip().lower())
        if status.strip():
            base_where += " AND pr.status = ?"
            base_params.append(status.strip().upper())
        if search.strip():
            like = f"%{search.strip()}%"
            base_where += " AND (pr.lab_no LIKE ? OR pr.patient_name LIKE ? OR pr.ref_doctor LIKE ? OR pr.phone LIKE ? OR pr.company_name LIKE ?)"
            base_params.extend([like, like, like, like, like])

        if rtype == "due_receive":
            base_where += " AND pr.due_amount > 0"
        elif rtype == "culture_reports":
            base_where += " AND pr.id IN (SELECT rp.report_id FROM report_panels rp WHERE rp.panel_type_snapshot = 'CULTURE')"

        rows = conn.fetchall(
            f"SELECT pr.* FROM patients_reports pr {base_where} ORDER BY pr.report_date_iso DESC, pr.id DESC LIMIT 1000",
            base_params,
        )

        # Attach panel names & prices cleanly in 1 query
        if rows:
            rep_ids = [int(r["id"]) for r in rows]
            ph = ",".join("?" for _ in rep_ids)
            rp_rows = conn.fetchall(
                f"SELECT * FROM report_panels WHERE report_id IN ({ph}) ORDER BY sort_order, id",
                rep_ids,
            )
        else:
            rp_rows = []

        rp_by_rep: Dict[int, List[Dict[str, Any]]] = {}
        for pr in rp_rows:
            rp_by_rep.setdefault(int(pr["report_id"]), []).append(pr)

        for r in rows:
            rps = rp_by_rep.get(int(r["id"]), [])
            r["panel_names"] = [x["panel_name_snapshot"] for x in rps]
            # Attach organism info for culture MIS view
            organisms = []
            for x in rps:
                if (x.get("panel_type_snapshot") or "").upper() == "CULTURE":
                    try:
                        cdata = json.loads(x.get("culture_data_json") or "{}")
                        if cdata.get("organism"):
                            organisms.append(cdata["organism"])
                    except Exception:
                        pass
            r["culture_organisms"] = organisms

        summary = {
            "count": len(rows),
            "total_gross": round(sum(float(x.get("gross_amount") or 0) for x in rows), 2),
            "total_discount": round(sum(float(x.get("discount_amount") or 0) for x in rows), 2),
            "total_net": round(sum(float(x.get("net_amount") or 0) for x in rows), 2),
            "total_paid": round(sum(float(x.get("paid_amount") or 0) for x in rows), 2),
            "total_due": round(sum(float(x.get("due_amount") or 0) for x in rows), 2),
            "total_commission": round(sum(float(x.get("commission_amount") or 0) for x in rows), 2),
        }

        if rtype == "dr_collection":
            dr_map: Dict[str, Dict[str, Any]] = {}
            for r in rows:
                key = r.get("ref_doctor") or "SELF"
                entry = dr_map.setdefault(key, {
                    "ref_doctor": key,
                    "doctor_id": r.get("doctor_id"),
                    "patient_count": 0,
                    "gross_amount": 0.0,
                    "discount_amount": 0.0,
                    "net_amount": 0.0,
                    "paid_amount": 0.0,
                    "due_amount": 0.0,
                    "commission_amount": 0.0,
                })
                entry["patient_count"] += 1
                entry["gross_amount"] = round(entry["gross_amount"] + float(r.get("gross_amount") or 0), 2)
                entry["discount_amount"] = round(entry["discount_amount"] + float(r.get("discount_amount") or 0), 2)
                entry["net_amount"] = round(entry["net_amount"] + float(r.get("net_amount") or 0), 2)
                entry["paid_amount"] = round(entry["paid_amount"] + float(r.get("paid_amount") or 0), 2)
                entry["due_amount"] = round(entry["due_amount"] + float(r.get("due_amount") or 0), 2)
                entry["commission_amount"] = round(entry["commission_amount"] + float(r.get("commission_amount") or 0), 2)
            return {"report_type": rtype, "summary": summary, "grouped_rows": sorted(dr_map.values(), key=lambda x: x["net_amount"], reverse=True), "rows": rows}

        if rtype == "test_collection":
            test_map: Dict[str, Dict[str, Any]] = {}
            for rp in rp_rows:
                key = rp["panel_name_snapshot"]
                entry = test_map.setdefault(key, {
                    "test_name": key,
                    "panel_id": rp["panel_id"],
                    "test_count": 0,
                    "total_amount": 0.0,
                })
                entry["test_count"] += 1
                entry["total_amount"] = round(entry["total_amount"] + float(rp.get("price_snapshot") or 0), 2)
            return {"report_type": rtype, "summary": summary, "grouped_rows": sorted(test_map.values(), key=lambda x: x["test_count"], reverse=True), "rows": rows}

        if rtype == "user_collection":
            u_map: Dict[str, Dict[str, Any]] = {}
            for r in rows:
                key = r.get("created_by_username") or "owner"
                entry = u_map.setdefault(key, {
                    "username": key,
                    "patient_count": 0,
                    "gross_amount": 0.0,
                    "discount_amount": 0.0,
                    "net_amount": 0.0,
                    "paid_amount": 0.0,
                    "due_amount": 0.0,
                })
                entry["patient_count"] += 1
                entry["gross_amount"] = round(entry["gross_amount"] + float(r.get("gross_amount") or 0), 2)
                entry["discount_amount"] = round(entry["discount_amount"] + float(r.get("discount_amount") or 0), 2)
                entry["net_amount"] = round(entry["net_amount"] + float(r.get("net_amount") or 0), 2)
                entry["paid_amount"] = round(entry["paid_amount"] + float(r.get("paid_amount") or 0), 2)
                entry["due_amount"] = round(entry["due_amount"] + float(r.get("due_amount") or 0), 2)
            return {"report_type": rtype, "summary": summary, "grouped_rows": sorted(u_map.values(), key=lambda x: x["paid_amount"], reverse=True), "rows": rows}

        if rtype == "company_search":
            c_map: Dict[str, Dict[str, Any]] = {}
            for r in rows:
                key = r.get("company_name") or "GENERAL"
                entry = c_map.setdefault(key, {
                    "company_name": key,
                    "patient_count": 0,
                    "net_amount": 0.0,
                    "paid_amount": 0.0,
                    "due_amount": 0.0,
                })
                entry["patient_count"] += 1
                entry["net_amount"] = round(entry["net_amount"] + float(r.get("net_amount") or 0), 2)
                entry["paid_amount"] = round(entry["paid_amount"] + float(r.get("paid_amount") or 0), 2)
                entry["due_amount"] = round(entry["due_amount"] + float(r.get("due_amount") or 0), 2)
            return {"report_type": rtype, "summary": summary, "grouped_rows": list(c_map.values()), "rows": rows}

        return {"report_type": rtype, "summary": summary, "grouped_rows": [], "rows": rows}


def delete_reports_by_date_range(user_id: int, from_date: str, to_date: str) -> Dict[str, Any]:
    if not from_date.strip() or not to_date.strip():
        raise ValueError("Both From Date and To Date are required")
    with db_session() as conn:
        cnt = int(
            conn.fetchscalar(
                "SELECT COUNT(*) FROM patients_reports WHERE user_id = ? AND report_date_iso >= ? AND report_date_iso <= ?",
                (user_id, from_date.strip(), to_date.strip()),
                0,
            ) or 0
        )
        conn.execute(
            "DELETE FROM patients_reports WHERE user_id = ? AND report_date_iso >= ? AND report_date_iso <= ?",
            (user_id, from_date.strip(), to_date.strip()),
        )
    return {"ok": True, "deleted_count": cnt}


def year_end_rollover(
    user_id: int, *, financial_year: str, lab_no_prefix: str = "", reset_lab_no: bool = True
) -> Dict[str, Any]:
    with db_session() as conn:
        if reset_lab_no:
            conn.execute(
                "UPDATE lab_settings SET financial_year = ?, lab_no_prefix = ?, next_lab_no = 1 WHERE user_id = ?",
                (financial_year.strip(), lab_no_prefix.strip(), user_id),
            )
        else:
            conn.execute(
                "UPDATE lab_settings SET financial_year = ?, lab_no_prefix = ? WHERE user_id = ?",
                (financial_year.strip(), lab_no_prefix.strip(), user_id),
            )
        return conn.fetchone("SELECT * FROM lab_settings WHERE user_id = ?", (user_id,)) or {}
