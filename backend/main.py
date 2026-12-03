"""FastAPI main application: API routes, Machine Simulator, PDF export, and static React serving."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from backend.database import db_session, init_db
from backend.logic import code128_svg, now_iso
from backend.machine_bridge.manager import bridge_manager, list_serial_ports
from backend.machine_bridge.parsers import parse_astm_message, parse_hl7_message, parse_kv_message
from backend.pdf_generator import generate_report_pdf
from backend.seed import seed_all_if_empty
from backend.services import (
    add_or_update_parameter,
    attach_machine_log_to_report,
    create_doctor,
    create_panel,
    create_report,
    delete_panel,
    delete_parameter,
    delete_report,
    get_report,
    get_report_by_lab_no,
    get_settings,
    ingest_machine_payload,
    list_doctors,
    list_panels,
    list_reports,
    update_panel,
    update_report,
    update_settings,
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


app = FastAPI(title="Dynamic Laboratory Information System (LIS)", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class DoctorIn(BaseModel):
    name: str
    qualification: str = ""
    phone: str = ""
    hospital: str = ""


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


@app.get("/api/health")
def health() -> Dict[str, Any]:
    return {"ok": True, "service": "Dynamic LIS"}


@app.get("/api/dashboard")
def dashboard_stats() -> Dict[str, Any]:
    with db_session() as conn:
        total_reports = conn.execute("SELECT COUNT(*) FROM patients_reports").fetchone()[0]
        pending_reports = conn.execute(
            "SELECT COUNT(*) FROM patients_reports WHERE status IN ('PENDING', 'IN_PROGRESS')"
        ).fetchone()[0]
        verified_reports = conn.execute(
            "SELECT COUNT(*) FROM patients_reports WHERE status IN ('VERIFIED', 'PRINTED', 'COMPLETED')"
        ).fetchone()[0]
        total_panels = conn.execute("SELECT COUNT(*) FROM test_panels WHERE is_active = 1").fetchone()[0]
        unmatched_logs = conn.execute(
            "SELECT COUNT(*) FROM machine_logs WHERE status = 'UNMATCHED'"
        ).fetchone()[0]
        recent_logs = [
            dict(r)
            for r in conn.execute(
                "SELECT id, machine_name, protocol, sample_id, status, received_at FROM machine_logs ORDER BY id DESC LIMIT 8"
            ).fetchall()
        ]
    return {
        "total_reports": total_reports,
        "pending_reports": pending_reports,
        "verified_reports": verified_reports,
        "total_panels": total_panels,
        "unmatched_logs": unmatched_logs,
        "machines": bridge_manager.get_statuses(),
        "recent_logs": recent_logs,
    }


@app.get("/api/settings")
def api_get_settings() -> Dict[str, Any]:
    return get_settings()


@app.put("/api/settings")
def api_update_settings(payload: Dict[str, Any]) -> Dict[str, Any]:
    return update_settings(payload)


@app.get("/api/doctors")
def api_list_doctors() -> List[Dict[str, Any]]:
    return list_doctors()


@app.post("/api/doctors")
def api_create_doctor(payload: DoctorIn) -> Dict[str, Any]:
    return create_doctor(payload.model_dump())


# --- Test Master ---

@app.get("/api/panels")
def api_list_panels() -> List[Dict[str, Any]]:
    return list_panels()


@app.post("/api/panels")
def api_create_panel(payload: Dict[str, Any]) -> Dict[str, Any]:
    try:
        return create_panel(payload)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.put("/api/panels/{panel_id}")
def api_update_panel(panel_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
    try:
        return update_panel(panel_id, payload)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.delete("/api/panels/{panel_id}")
def api_delete_panel(panel_id: int) -> Dict[str, Any]:
    delete_panel(panel_id)
    return {"ok": True}


@app.post("/api/panels/{panel_id}/parameters")
def api_upsert_parameter(panel_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
    try:
        return add_or_update_parameter(panel_id, payload)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.delete("/api/parameters/{param_id}")
def api_delete_parameter(param_id: int) -> Dict[str, Any]:
    delete_parameter(param_id)
    return {"ok": True}


# --- Patient Reports ---

@app.get("/api/reports")
def api_list_reports(search: str = "", status: str = "") -> List[Dict[str, Any]]:
    return list_reports(search=search, status=status)


@app.post("/api/reports")
def api_create_report(payload: Dict[str, Any]) -> Dict[str, Any]:
    try:
        return create_report(payload)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/reports/by-lab/{lab_no}")
def api_get_report_by_lab(lab_no: str) -> Dict[str, Any]:
    rep = get_report_by_lab_no(lab_no)
    if not rep:
        raise HTTPException(status_code=404, detail="Report not found")
    return rep


@app.get("/api/reports/{report_id}")
def api_get_report(report_id: int) -> Dict[str, Any]:
    rep = get_report(report_id)
    if not rep:
        raise HTTPException(status_code=404, detail="Report not found")
    return rep


@app.put("/api/reports/{report_id}")
def api_update_report(report_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
    try:
        return update_report(report_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.delete("/api/reports/{report_id}")
def api_delete_report(report_id: int) -> Dict[str, Any]:
    delete_report(report_id)
    return {"ok": True}


@app.get("/api/reports/{report_id}/pdf")
def api_report_pdf(report_id: int, download: int = Query(0)) -> Response:
    rep = get_report(report_id)
    if not rep:
        raise HTTPException(status_code=404, detail="Report not found")
    settings = get_settings()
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


# --- Machines & Integration ---

@app.get("/api/machines")
def api_list_machines() -> Dict[str, Any]:
    return {
        "machines": bridge_manager.get_statuses(),
        "serial_ports": list_serial_ports(),
    }


@app.post("/api/machines")
def api_create_machine(payload: MachineIn) -> Dict[str, Any]:
    with db_session() as conn:
        cur = conn.execute(
            """
            INSERT INTO machines (name, protocol, host, port, serial_port, baud_rate, is_enabled, auto_verify, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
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
                now_iso(),
            ),
        )
        mid = int(cur.lastrowid)
    bridge_manager.reload()
    return {"id": mid, "machines": bridge_manager.get_statuses()}


@app.put("/api/machines/{machine_id}")
def api_update_machine(machine_id: int, payload: MachineIn) -> Dict[str, Any]:
    with db_session() as conn:
        conn.execute(
            """
            UPDATE machines SET
                name = ?, protocol = ?, host = ?, port = ?, serial_port = ?,
                baud_rate = ?, is_enabled = ?, auto_verify = ?
            WHERE id = ?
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
            ),
        )
    bridge_manager.reload()
    return {"ok": True, "machines": bridge_manager.get_statuses()}


@app.delete("/api/machines/{machine_id}")
def api_delete_machine(machine_id: int) -> Dict[str, Any]:
    with db_session() as conn:
        conn.execute("DELETE FROM machines WHERE id = ?", (machine_id,))
    bridge_manager.reload()
    return {"ok": True}


@app.get("/api/machine-mappings")
def api_list_mappings() -> List[Dict[str, Any]]:
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT mpm.*, tp.name AS parameter_name, tp.code AS parameter_code, pl.name AS panel_name, m.name AS machine_name
            FROM machine_param_mappings mpm
            JOIN test_parameters tp ON tp.id = mpm.parameter_id
            JOIN test_panels pl ON pl.id = tp.panel_id
            LEFT JOIN machines m ON m.id = mpm.machine_id
            ORDER BY mpm.machine_code
            """
        ).fetchall()
        return [dict(r) for r in rows]


@app.post("/api/machine-mappings")
def api_create_mapping(payload: MappingIn) -> Dict[str, Any]:
    with db_session() as conn:
        conn.execute("DELETE FROM machine_param_mappings WHERE machine_id IS ? AND machine_code = ?", (payload.machine_id, payload.machine_code.strip().upper()))
        conn.execute(
            "INSERT INTO machine_param_mappings (machine_id, machine_code, parameter_id) VALUES (?, ?, ?)",
            (payload.machine_id, payload.machine_code.strip().upper(), payload.parameter_id),
        )
    return {"ok": True}


@app.delete("/api/machine-mappings/{mapping_id}")
def api_delete_mapping(mapping_id: int) -> Dict[str, Any]:
    with db_session() as conn:
        conn.execute("DELETE FROM machine_param_mappings WHERE id = ?", (mapping_id,))
    return {"ok": True}


@app.get("/api/machine-logs")
def api_list_machine_logs(limit: int = 50) -> List[Dict[str, Any]]:
    with db_session() as conn:
        rows = conn.execute(
            "SELECT * FROM machine_logs ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]


@app.post("/api/machine-logs/{log_id}/attach")
def api_attach_log(log_id: int, payload: AttachLogIn) -> Dict[str, Any]:
    try:
        return attach_machine_log_to_report(log_id, payload.lab_no)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/machines/simulate")
def api_simulate_machine(payload: MachineSimulateIn) -> Dict[str, Any]:
    """Ingest a simulated or pasted HL7, ASTM, or Key-Value packet directly into the LIS."""
    proto = payload.protocol.upper()
    if "HL7" in proto:
        parsed = parse_hl7_message(payload.raw_payload)
    elif "ASTM" in proto:
        parsed = parse_astm_message(payload.raw_payload)
    else:
        parsed = parse_kv_message(payload.raw_payload)
    return ingest_machine_payload(
        machine_id=None,
        machine_name=payload.machine_name,
        protocol=f"{proto}_SIM",
        sample_id=parsed.sample_id,
        raw_payload=payload.raw_payload,
        parsed_results=parsed.results,
    )


# Serve production React build if available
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
