"""FastAPI main application: Multi-User Auth, LIS APIs, Doctor Commissions, Billing, Backup, and React UI."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from backend.auth import (
    create_session_token,
    get_current_user,
    hash_password,
    revoke_session_token,
    verify_password,
)
from backend.database import IS_POSTGRES, db_session, init_db
from backend.logic import code128_svg, now_iso, today_iso
from backend.machine_bridge.manager import bridge_manager, list_serial_ports
from backend.machine_bridge.parsers import parse_astm_message, parse_hl7_message, parse_kv_message
from backend.pdf_generator import generate_report_pdf
from backend.seed import seed_all_if_empty, seed_starter_workspace_for_user, sync_standard_test_catalog
from backend.services import (
    add_or_update_parameter,
    attach_machine_log_to_report,
    batch_update_panels_order_short,
    collect_report_due,
    create_panel,
    create_report,
    delete_company,
    delete_doctor,
    delete_microbiology_item,
    delete_panel,
    delete_parameter,
    delete_report,
    delete_reports_by_date_range,
    export_user_backup,
    get_billing_ledger,
    get_doctor_ledger,
    get_mis_report_data,
    get_report,
    get_report_by_lab_no,
    get_settings,
    import_user_backup,
    ingest_machine_payload,
    list_companies_with_prices,
    list_doctors_with_summary,
    list_microbiology_items,
    list_panels,
    list_reports,
    record_doctor_payout,
    set_company_panel_prices,
    update_panel,
    update_report,
    update_settings,
    upsert_company,
    upsert_doctor,
    upsert_microbiology_item,
    year_end_rollover,
)

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIST = BASE_DIR / "frontend" / "dist"


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    seed_all_if_empty()
    bridge_manager.reload()
    try:
        yield
    finally:
        bridge_manager.stop_all()


app = FastAPI(title="Dynamic Laboratory Management System (LIMS)", version="2.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class RegisterIn(BaseModel):
    username: str
    password: str
    full_name: str
    lab_name: str = "MY DIAGNOSTIC LABORATORY"
    email: str = ""


class LoginIn(BaseModel):
    username: str
    password: str


class DoctorIn(BaseModel):
    id: Optional[int] = None
    name: str
    qualification: str = ""
    phone: str = ""
    hospital: str = ""
    commission_percent: float = 20.0
    commission_type: str = "PERCENT"


class PayoutIn(BaseModel):
    amount: float
    payment_date: str = ""
    payment_mode: str = "CASH"
    notes: str = ""


class CollectDueIn(BaseModel):
    amount: float
    payment_mode: str = "CASH"


class MachineIn(BaseModel):
    name: str
    protocol: str = "HL7_TCP"
    host: str = "0.0.0.0"
    port: int = 5100
    serial_port: str = "COM3"
    baud_rate: int = 9600
    is_enabled: int = 1
    auto_verify: int = 0


class MachineSimulateIn(BaseModel):
    protocol: str = "HL7"
    machine_name: str = "Simulated CBC Analyzer"
    raw_payload: str


class MappingIn(BaseModel):
    machine_id: Optional[int] = None
    machine_code: str
    parameter_id: int


class AttachLogIn(BaseModel):
    lab_no: str


class StaffUserIn(BaseModel):
    username: str
    password: str
    full_name: str
    role: str = "STAFF"


class DeleteByDateIn(BaseModel):
    from_date: str
    to_date: str


class YearEndIn(BaseModel):
    financial_year: str
    lab_no_prefix: str = ""
    reset_lab_no: bool = True


def _wid(user: Dict[str, Any]) -> int:
    return int(user.get("workspace_id") or user["id"])


@app.get("/api/health")
def health() -> Dict[str, Any]:
    return {
        "ok": True,
        "service": "Dynamic LIS",
        "db_mode": "PostgreSQL (Persistent Cloud)" if IS_POSTGRES else "SQLite (Local)",
    }


# ==================== AUTHENTICATION ====================

@app.post("/api/auth/register")
def api_register(payload: RegisterIn) -> Dict[str, Any]:
    uname = payload.username.strip().lower()
    if len(uname) < 3:
        raise HTTPException(status_code=400, detail="Username must be at least 3 characters")
    if len(payload.password) < 4:
        raise HTTPException(status_code=400, detail="Password must be at least 4 characters")

    with db_session() as conn:
        if conn.fetchone("SELECT id FROM users WHERE username = ?", (uname,)):
            raise HTTPException(status_code=400, detail="Username already exists")
        uid = conn.insert(
            """
            INSERT INTO users (username, email, full_name, lab_name, password_hash, role, is_active, created_at)
            VALUES (?, ?, ?, ?, ?, 'LAB_OWNER', 1, ?)
            """,
            (
                uname,
                payload.email.strip(),
                payload.full_name.strip(),
                payload.lab_name.strip() or "MY DIAGNOSTIC LABORATORY",
                hash_password(payload.password),
                now_iso(),
            ),
        )
        seed_starter_workspace_for_user(
            conn,
            uid,
            lab_name=payload.lab_name.strip() or "MY DIAGNOSTIC LABORATORY",
            email=payload.email.strip(),
            seed_tcp_machines=False,
        )
        user = conn.fetchone("SELECT id, username, email, full_name, lab_name, role FROM users WHERE id = ?", (uid,))

    token = create_session_token(uid)
    return {"token": token, "user": user}


@app.post("/api/auth/login")
def api_login(payload: LoginIn) -> Dict[str, Any]:
    uname = payload.username.strip().lower()
    with db_session() as conn:
        row = conn.fetchone("SELECT * FROM users WHERE username = ? AND is_active = 1", (uname,))
    if not row or not verify_password(payload.password, row["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    token = create_session_token(int(row["id"]))
    user = {k: row[k] for k in ("id", "username", "email", "full_name", "lab_name", "role", "owner_user_id")}
    user["workspace_id"] = int(row["owner_user_id"]) if row.get("owner_user_id") else int(row["id"])
    return {"token": token, "user": user}


@app.post("/api/auth/logout")
def api_logout(authorization: Optional[str] = Header(None)) -> Dict[str, Any]:
    if authorization and authorization.lower().startswith("bearer "):
        revoke_session_token(authorization.split(" ", 1)[1].strip())
    return {"ok": True}


@app.get("/api/auth/me")
def api_me(user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    return {"user": user, "db_mode": "PostgreSQL" if IS_POSTGRES else "SQLite"}


@app.get("/api/users/staff")
def api_list_staff(user: Dict[str, Any] = Depends(get_current_user)) -> List[Dict[str, Any]]:
    wid = _wid(user)
    with db_session() as conn:
        return conn.fetchall(
            """
            SELECT id, username, full_name, role, owner_user_id, is_active, created_at
            FROM users
            WHERE id = ? OR owner_user_id = ?
            ORDER BY id
            """,
            (wid, wid),
        )


@app.post("/api/users/staff")
def api_create_staff(payload: StaffUserIn, user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    if user.get("owner_user_id"):
        raise HTTPException(status_code=403, detail="Only lab owner can create new operator users")
    uname = payload.username.strip().lower()
    if len(uname) < 3:
        raise HTTPException(status_code=400, detail="Username must be at least 3 characters")
    if len(payload.password) < 4:
        raise HTTPException(status_code=400, detail="Password must be at least 4 characters")
    wid = _wid(user)
    with db_session() as conn:
        if conn.fetchone("SELECT id FROM users WHERE username = ?", (uname,)):
            raise HTTPException(status_code=400, detail="Username already exists")
        sid = conn.insert(
            """
            INSERT INTO users (username, email, full_name, lab_name, password_hash, role, owner_user_id, is_active, created_at)
            VALUES (?, '', ?, ?, ?, ?, ?, 1, ?)
            """,
            (
                uname,
                payload.full_name.strip(),
                user.get("lab_name", "MY LABORATORY"),
                hash_password(payload.password),
                (payload.role or "STAFF").strip().upper(),
                wid,
                now_iso(),
            ),
        )
        return conn.fetchone(
            "SELECT id, username, full_name, role, owner_user_id, is_active, created_at FROM users WHERE id = ?",
            (sid,),
        ) or {}


@app.delete("/api/users/staff/{staff_id}")
def api_delete_staff(staff_id: int, user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    if user.get("owner_user_id"):
        raise HTTPException(status_code=403, detail="Only lab owner can remove operator users")
    wid = _wid(user)
    if staff_id == wid:
        raise HTTPException(status_code=400, detail="Cannot delete main lab owner account")
    with db_session() as conn:
        conn.execute("UPDATE users SET is_active = 0 WHERE id = ? AND owner_user_id = ?", (staff_id, wid))
        conn.execute("DELETE FROM user_sessions WHERE user_id = ?", (staff_id,))
    return {"ok": True}


# ==================== DASHBOARD ====================

@app.get("/api/dashboard")
def dashboard_stats(user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    uid = _wid(user)
    today = today_iso()
    with db_session() as conn:
        total_reports = int(conn.fetchscalar("SELECT COUNT(*) FROM patients_reports WHERE user_id = ?", (uid,), 0) or 0)
        pending_reports = int(
            conn.fetchscalar(
                "SELECT COUNT(*) FROM patients_reports WHERE user_id = ? AND status IN ('PENDING', 'IN_PROGRESS')",
                (uid,),
                0,
            ) or 0
        )
        verified_reports = int(
            conn.fetchscalar(
                "SELECT COUNT(*) FROM patients_reports WHERE user_id = ? AND status IN ('VERIFIED', 'PRINTED', 'COMPLETED')",
                (uid,),
                0,
            ) or 0
        )
        total_panels = int(
            conn.fetchscalar("SELECT COUNT(*) FROM test_panels WHERE user_id = ? AND is_active = 1", (uid,), 0) or 0
        )
        today_agg = conn.fetchone(
            """
            SELECT COUNT(*) AS cnt,
                   COALESCE(SUM(net_amount), 0) AS today_net,
                   COALESCE(SUM(paid_amount), 0) AS today_paid,
                   COALESCE(SUM(due_amount), 0) AS today_due
            FROM patients_reports
            WHERE user_id = ? AND report_date_iso = ?
            """,
            (uid, today),
        ) or {}
        overall_agg = conn.fetchone(
            """
            SELECT COALESCE(SUM(net_amount), 0) AS all_net,
                   COALESCE(SUM(paid_amount), 0) AS all_paid,
                   COALESCE(SUM(due_amount), 0) AS all_due,
                   COALESCE(SUM(commission_amount), 0) AS all_commission
            FROM patients_reports
            WHERE user_id = ?
            """,
            (uid,),
        ) or {}
        unmatched_logs = int(
            conn.fetchscalar("SELECT COUNT(*) FROM machine_logs WHERE user_id = ? AND status = 'UNMATCHED'", (uid,), 0) or 0
        )
        recent_logs = conn.fetchall(
            "SELECT id, machine_name, protocol, sample_id, status, received_at FROM machine_logs WHERE user_id = ? ORDER BY id DESC LIMIT 8",
            (uid,),
        )
    return {
        "total_reports": total_reports,
        "pending_reports": pending_reports,
        "verified_reports": verified_reports,
        "total_panels": total_panels,
        "today_patients": int(today_agg.get("cnt") or 0),
        "today_collection": round(float(today_agg.get("today_paid") or 0.0), 2),
        "today_net": round(float(today_agg.get("today_net") or 0.0), 2),
        "total_due": round(float(overall_agg.get("all_due") or 0.0), 2),
        "total_revenue": round(float(overall_agg.get("all_net") or 0.0), 2),
        "total_commission": round(float(overall_agg.get("all_commission") or 0.0), 2),
        "unmatched_logs": unmatched_logs,
        "machines": bridge_manager.get_statuses(user_id=uid),
        "recent_logs": recent_logs,
        "db_mode": "PostgreSQL (Persistent)" if IS_POSTGRES else "SQLite (Local)",
    }


# ==================== SETTINGS & BACKUP ====================

@app.get("/api/settings")
def api_get_settings(user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    return get_settings(_wid(user))


@app.put("/api/settings")
def api_update_settings(payload: Dict[str, Any], user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    return update_settings(_wid(user), payload)


@app.get("/api/backup/export")
def api_export_backup(user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    return export_user_backup(_wid(user))


@app.post("/api/backup/import")
def api_import_backup(payload: Dict[str, Any], user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    try:
        return import_user_backup(_wid(user), payload)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


# ==================== DOCTORS & COMMISSION LEDGER ====================

@app.get("/api/doctors")
def api_list_doctors(
    from_date: str = "",
    to_date: str = "",
    user: Dict[str, Any] = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    return list_doctors_with_summary(_wid(user), from_date=from_date, to_date=to_date)


@app.post("/api/doctors")
def api_create_doctor(payload: DoctorIn, user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    try:
        return upsert_doctor(_wid(user), payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.put("/api/doctors/{doctor_id}")
def api_update_doctor(doctor_id: int, payload: DoctorIn, user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    data = payload.model_dump()
    data["id"] = doctor_id
    return upsert_doctor(_wid(user), data)


@app.delete("/api/doctors/{doctor_id}")
def api_delete_doctor(doctor_id: int, user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    delete_doctor(_wid(user), doctor_id)
    return {"ok": True}


@app.get("/api/doctors/{doctor_id}/ledger")
def api_doctor_ledger(
    doctor_id: int,
    from_date: str = "",
    to_date: str = "",
    user: Dict[str, Any] = Depends(get_current_user),
) -> Dict[str, Any]:
    try:
        return get_doctor_ledger(_wid(user), doctor_id, from_date=from_date, to_date=to_date)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.post("/api/doctors/{doctor_id}/payouts")
def api_record_payout(doctor_id: int, payload: PayoutIn, user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    try:
        return record_doctor_payout(_wid(user), doctor_id, payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


# ==================== BILLING, MIS REPORTS & UTILITIES ====================

@app.get("/api/billing")
def api_billing_ledger(
    from_date: str = "",
    to_date: str = "",
    payment_mode: str = "",
    user: Dict[str, Any] = Depends(get_current_user),
) -> Dict[str, Any]:
    return get_billing_ledger(_wid(user), from_date=from_date, to_date=to_date, payment_mode=payment_mode)


@app.get("/api/mis/{report_type}")
def api_mis_reports(
    report_type: str,
    from_date: str = "",
    to_date: str = "",
    doctor_id: Optional[int] = None,
    company_id: Optional[int] = None,
    username: str = "",
    search: str = "",
    status: str = "",
    user: Dict[str, Any] = Depends(get_current_user),
) -> Dict[str, Any]:
    return get_mis_report_data(
        _wid(user),
        report_type,
        from_date=from_date,
        to_date=to_date,
        doctor_id=doctor_id,
        company_id=company_id,
        username=username,
        search=search,
        status=status,
    )


@app.post("/api/utilities/delete-by-date")
def api_delete_by_date(payload: DeleteByDateIn, user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    if user.get("owner_user_id"):
        raise HTTPException(status_code=403, detail="Only lab owner can delete records by date range")
    try:
        return delete_reports_by_date_range(_wid(user), payload.from_date, payload.to_date)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/utilities/year-end")
def api_year_end(payload: YearEndIn, user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    if user.get("owner_user_id"):
        raise HTTPException(status_code=403, detail="Only lab owner can perform Year End rollover")
    return year_end_rollover(
        _wid(user),
        financial_year=payload.financial_year,
        lab_no_prefix=payload.lab_no_prefix,
        reset_lab_no=payload.reset_lab_no,
    )


# ==================== COMPANY RATE CARDS & MICROBIOLOGY MASTER ====================

@app.get("/api/companies")
def api_list_companies(user: Dict[str, Any] = Depends(get_current_user)) -> List[Dict[str, Any]]:
    return list_companies_with_prices(_wid(user))


@app.post("/api/companies")
def api_create_company(payload: Dict[str, Any], user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    try:
        return upsert_company(_wid(user), payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.put("/api/companies/{company_id}")
def api_update_company(company_id: int, payload: Dict[str, Any], user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    payload["id"] = company_id
    try:
        return upsert_company(_wid(user), payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.put("/api/companies/{company_id}/prices")
def api_set_company_prices(company_id: int, payload: Dict[str, Any], user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    try:
        return set_company_panel_prices(_wid(user), company_id, payload.get("panel_prices") or {})
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.delete("/api/companies/{company_id}")
def api_delete_company(company_id: int, user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    delete_company(_wid(user), company_id)
    return {"ok": True}


@app.get("/api/microbiology")
def api_list_microbiology(item_type: str = "", user: Dict[str, Any] = Depends(get_current_user)) -> List[Dict[str, Any]]:
    return list_microbiology_items(_wid(user), item_type=item_type)


@app.post("/api/microbiology")
def api_upsert_microbiology(payload: Dict[str, Any], user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    try:
        return upsert_microbiology_item(_wid(user), payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.delete("/api/microbiology/{item_id}")
def api_delete_microbiology(item_id: int, user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    delete_microbiology_item(_wid(user), item_id)
    return {"ok": True}


# ==================== TEST MASTER ====================

@app.get("/api/panels")
def api_list_panels(user: Dict[str, Any] = Depends(get_current_user)) -> List[Dict[str, Any]]:
    return list_panels(_wid(user))


@app.post("/api/panels")
def api_create_panel(payload: Dict[str, Any], user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    try:
        return create_panel(_wid(user), payload)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.put("/api/panels/batch-order")
def api_batch_order_panels(payload: Dict[str, Any], user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    return batch_update_panels_order_short(_wid(user), payload.get("items") or [])


@app.post("/api/panels/sync-catalog")
def api_sync_catalog(user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    with db_session() as conn:
        added = sync_standard_test_catalog(conn, _wid(user))
    return {"ok": True, "added_count": added}


@app.put("/api/panels/{panel_id}")
def api_update_panel(panel_id: int, payload: Dict[str, Any], user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    try:
        return update_panel(_wid(user), panel_id, payload)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.delete("/api/panels/{panel_id}")
def api_delete_panel(panel_id: int, user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    delete_panel(_wid(user), panel_id)
    return {"ok": True}


@app.post("/api/panels/{panel_id}/parameters")
def api_upsert_parameter(panel_id: int, payload: Dict[str, Any], user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    try:
        return add_or_update_parameter(_wid(user), panel_id, payload)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.delete("/api/parameters/{param_id}")
def api_delete_parameter(param_id: int, user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    delete_parameter(_wid(user), param_id)
    return {"ok": True}


# ==================== PATIENT REPORTS ====================

@app.get("/api/reports")
def api_list_reports(
    search: str = "",
    status: str = "",
    from_date: str = "",
    to_date: str = "",
    panel_type: str = "",
    user: Dict[str, Any] = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    return list_reports(_wid(user), search=search, status=status, from_date=from_date, to_date=to_date, panel_type=panel_type)


@app.post("/api/reports")
def api_create_report(payload: Dict[str, Any], user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    try:
        return create_report(
            _wid(user),
            payload,
            actor_user_id=int(user["id"]),
            actor_username=user.get("username", ""),
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/reports/by-lab/{lab_no}")
def api_get_report_by_lab(lab_no: str, user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    rep = get_report_by_lab_no(_wid(user), lab_no)
    if not rep:
        raise HTTPException(status_code=404, detail="Report not found")
    return rep


@app.get("/api/reports/{report_id}")
def api_get_report(report_id: int, user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    rep = get_report(_wid(user), report_id)
    if not rep:
        raise HTTPException(status_code=404, detail="Report not found")
    return rep


@app.put("/api/reports/{report_id}")
def api_update_report(report_id: int, payload: Dict[str, Any], user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    try:
        return update_report(_wid(user), report_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/reports/{report_id}/collect-due")
def api_collect_due(report_id: int, payload: CollectDueIn, user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    try:
        return collect_report_due(_wid(user), report_id, payload.amount, payload.payment_mode)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.delete("/api/reports/{report_id}")
def api_delete_report(report_id: int, user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    delete_report(_wid(user), report_id)
    return {"ok": True}


@app.get("/api/reports/{report_id}/pdf")
def api_report_pdf(
    report_id: int,
    download: int = Query(0),
    user: Dict[str, Any] = Depends(get_current_user),
) -> Response:
    uid = _wid(user)
    rep = get_report(uid, report_id)
    if not rep:
        raise HTTPException(status_code=404, detail="Report not found")
    settings = get_settings(uid)
    pdf_bytes = generate_report_pdf(rep, settings)
    disp = "attachment" if download else "inline"
    safe_name = f"Report_LabNo_{rep['lab_no']}_{rep['patient_name'].replace(' ', '_')}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'{disp}; filename="{safe_name}"'},
    )


@app.get("/api/barcode/{text}")
def api_barcode_svg(text: str) -> Response:
    return Response(content=code128_svg(text), media_type="image/svg+xml")


# ==================== MACHINES & INTEGRATION ====================

@app.get("/api/machines")
def api_list_machines(user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    return {
        "machines": bridge_manager.get_statuses(user_id=_wid(user)),
        "serial_ports": list_serial_ports(),
    }


@app.post("/api/machines")
def api_create_machine(payload: MachineIn, user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    uid = _wid(user)
    with db_session() as conn:
        mid = conn.insert(
            """
            INSERT INTO machines (user_id, name, protocol, host, port, serial_port, baud_rate, is_enabled, auto_verify, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                uid,
                payload.name.strip(),
                payload.protocol.upper(),
                payload.host.strip(),
                payload.port,
                payload.serial_port.strip(),
                payload.baud_rate,
                payload.is_enabled,
                payload.auto_verify,
                now_iso(),
            ),
        )
    bridge_manager.reload()
    return {"id": mid, "machines": bridge_manager.get_statuses(user_id=uid)}


@app.put("/api/machines/{machine_id}")
def api_update_machine(machine_id: int, payload: MachineIn, user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    uid = _wid(user)
    with db_session() as conn:
        conn.execute(
            """
            UPDATE machines SET
                name = ?, protocol = ?, host = ?, port = ?, serial_port = ?,
                baud_rate = ?, is_enabled = ?, auto_verify = ?
            WHERE id = ? AND user_id = ?
            """,
            (
                payload.name.strip(),
                payload.protocol.upper(),
                payload.host.strip(),
                payload.port,
                payload.serial_port.strip(),
                payload.baud_rate,
                payload.is_enabled,
                payload.auto_verify,
                machine_id,
                uid,
            ),
        )
    bridge_manager.reload()
    return {"ok": True, "machines": bridge_manager.get_statuses(user_id=uid)}


@app.delete("/api/machines/{machine_id}")
def api_delete_machine(machine_id: int, user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    with db_session() as conn:
        conn.execute("DELETE FROM machines WHERE id = ? AND user_id = ?", (machine_id, _wid(user)))
    bridge_manager.reload()
    return {"ok": True}


@app.get("/api/machine-mappings")
def api_list_mappings(user: Dict[str, Any] = Depends(get_current_user)) -> List[Dict[str, Any]]:
    with db_session() as conn:
        return conn.fetchall(
            """
            SELECT mpm.*, tp.name AS parameter_name, tp.code AS parameter_code, pl.name AS panel_name, m.name AS machine_name
            FROM machine_param_mappings mpm
            JOIN test_parameters tp ON tp.id = mpm.parameter_id
            JOIN test_panels pl ON pl.id = tp.panel_id
            LEFT JOIN machines m ON m.id = mpm.machine_id
            WHERE mpm.user_id = ?
            ORDER BY mpm.machine_code
            """,
            (_wid(user),),
        )


@app.post("/api/machine-mappings")
def api_create_mapping(payload: MappingIn, user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    uid = _wid(user)
    mcode = payload.machine_code.strip().upper()
    with db_session() as conn:
        if payload.machine_id is None:
            conn.execute(
                "DELETE FROM machine_param_mappings WHERE user_id = ? AND machine_id IS NULL AND machine_code = ?",
                (uid, mcode),
            )
        else:
            conn.execute(
                "DELETE FROM machine_param_mappings WHERE user_id = ? AND machine_id = ? AND machine_code = ?",
                (uid, payload.machine_id, mcode),
            )
        conn.execute(
            "INSERT INTO machine_param_mappings (user_id, machine_id, machine_code, parameter_id) VALUES (?, ?, ?, ?)",
            (uid, payload.machine_id, mcode, payload.parameter_id),
        )
    return {"ok": True}


@app.delete("/api/machine-mappings/{mapping_id}")
def api_delete_mapping(mapping_id: int, user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    with db_session() as conn:
        conn.execute("DELETE FROM machine_param_mappings WHERE id = ? AND user_id = ?", (mapping_id, _wid(user)))
    return {"ok": True}


@app.get("/api/machine-logs")
def api_list_machine_logs(limit: int = 50, user: Dict[str, Any] = Depends(get_current_user)) -> List[Dict[str, Any]]:
    with db_session() as conn:
        return conn.fetchall(
            "SELECT * FROM machine_logs WHERE user_id = ? ORDER BY id DESC LIMIT ?",
            (_wid(user), limit),
        )


@app.post("/api/machine-logs/{log_id}/attach")
def api_attach_log(log_id: int, payload: AttachLogIn, user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    try:
        return attach_machine_log_to_report(_wid(user), log_id, payload.lab_no)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/machines/simulate")
def api_simulate_machine(payload: MachineSimulateIn, user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    proto = payload.protocol.upper()
    if "HL7" in proto:
        parsed = parse_hl7_message(payload.raw_payload)
    elif "ASTM" in proto:
        parsed = parse_astm_message(payload.raw_payload)
    else:
        parsed = parse_kv_message(payload.raw_payload)
    return ingest_machine_payload(
        user_id=_wid(user),
        machine_id=None,
        machine_name=payload.machine_name,
        protocol=f"{proto}_SIM",
        sample_id=parsed.sample_id,
        raw_payload=payload.raw_payload,
        parsed_results=parsed.results,
    )


if FRONTEND_DIST.exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="API endpoint not found")
        candidate = FRONTEND_DIST / full_path
        if full_path and candidate.is_file():
            return FileResponse(str(candidate))
        return FileResponse(str(FRONTEND_DIST / "index.html"))
