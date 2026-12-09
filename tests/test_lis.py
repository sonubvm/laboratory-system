"""End-to-end tests: Multi-User Auth, Isolation, Billing, Doctor Commission, Backup, PDF & Machine Bridge."""

from __future__ import annotations

import os
import socket
import tempfile
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

_TMP_DIR = tempfile.mkdtemp(prefix="lis_v2_test_")
os.environ["LAB_DATA_DIR"] = _TMP_DIR
os.environ["LAB_DB_PATH"] = str(Path(_TMP_DIR) / "test_lab_v2.db")
os.environ.pop("DATABASE_URL", None)

from backend.main import app  # noqa: E402
from backend.machine_bridge.parsers import MLLP_END, MLLP_START  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_multi_user_isolation_and_persistent_settings(client: TestClient):
    # 1. Demo login works and starts with 0 patients
    l1 = client.post("/api/auth/login", json={"username": "demo", "password": "demo123"})
    assert l1.status_code == 200
    tok_demo = l1.json()["token"]

    assert client.get("/api/reports", headers=_auth_headers(tok_demo)).json() == []

    # 2. Register User A and User B with separate lab settings
    reg_a = client.post(
        "/api/auth/register",
        json={
            "username": "lab_alpha",
            "password": "passA123",
            "full_name": "Alpha Owner",
            "lab_name": "ALPHA PATHOLOGY LAB",
        },
    )
    assert reg_a.status_code == 200
    tok_a = reg_a.json()["token"]

    reg_b = client.post(
        "/api/auth/register",
        json={
            "username": "lab_beta",
            "password": "passB123",
            "full_name": "Beta Owner",
            "lab_name": "BETA DIAGNOSTICS",
        },
    )
    assert reg_b.status_code == 200
    tok_b = reg_b.json()["token"]

    # Update Alpha settings and verify Beta settings remain completely isolated
    client.put(
        "/api/settings",
        headers=_auth_headers(tok_a),
        json={"lab_name": "ALPHA CUSTOM LAB", "phone": "9999911111", "show_lab_header": 1},
    )
    s_a = client.get("/api/settings", headers=_auth_headers(tok_a)).json()
    s_b = client.get("/api/settings", headers=_auth_headers(tok_b)).json()
    assert s_a["lab_name"] == "ALPHA CUSTOM LAB"
    assert s_a["phone"] == "9999911111"
    assert s_b["lab_name"] == "BETA DIAGNOSTICS"

    # Unauthenticated requests must be rejected
    assert client.get("/api/settings").status_code == 401


def test_doctor_commission_billing_pdf_and_backup(client: TestClient):
    reg = client.post(
        "/api/auth/register",
        json={
            "username": "comm_lab",
            "password": "secret123",
            "full_name": "Comm Owner",
            "lab_name": "CARE LABS",
        },
    )
    assert reg.status_code == 200
    tok = reg.json()["token"]
    hdr = _auth_headers(tok)

    # Create Doctor with 25% commission
    doc = client.post(
        "/api/doctors",
        headers=hdr,
        json={"name": "DR. MEHTA", "qualification": "MD", "phone": "9811122233", "commission_percent": 25.0},
    ).json()
    assert doc["commission_percent"] == 25.0

    panels = client.get("/api/panels", headers=hdr).json()
    cbc = next(p for p in panels if p["code"] == "CBC")     # price 400
    widal = next(p for p in panels if p["code"] == "WIDAL") # price 250

    # Create Patient 1 under DR. MEHTA: gross=650, discount=50 -> net=600, paid=400 -> due=200, comm 25% = 150
    rep1 = client.post(
        "/api/reports",
        headers=hdr,
        json={
            "patient_name": "PRIYA SHARMA",
            "age_value": 28,
            "sex": "F",
            "doctor_id": doc["id"],
            "panel_ids": [cbc["id"], widal["id"]],
            "discount_amount": 50,
            "paid_amount": 400,
            "payment_mode": "UPI",
        },
    ).json()
    assert rep1["gross_amount"] == 650.0
    assert rep1["discount_amount"] == 50.0
    assert rep1["net_amount"] == 600.0
    assert rep1["paid_amount"] == 400.0
    assert rep1["due_amount"] == 200.0
    assert rep1["commission_amount"] == 150.0

    # Create Patient 2 under same DR. MEHTA: CBC only (400), no discount -> comm 25% = 100
    rep2 = client.post(
        "/api/reports",
        headers=hdr,
        json={
            "patient_name": "ROHIT VERMA",
            "age_value": 45,
            "sex": "M",
            "doctor_id": doc["id"],
            "panel_ids": [cbc["id"]],
        },
    ).json()
    assert rep2["net_amount"] == 400.0
    assert rep2["paid_amount"] == 400.0
    assert rep2["commission_amount"] == 100.0

    # Test per-report dynamic price override + master rate update
    rep_custom = client.post(
        "/api/reports",
        headers=hdr,
        json={
            "patient_name": "CUSTOM RATE PT",
            "age_value": 30,
            "sex": "M",
            "panel_ids": [cbc["id"]],
            "panel_prices": {str(cbc["id"]): 300},
        },
    ).json()
    assert rep_custom["gross_amount"] == 300.0
    assert rep_custom["net_amount"] == 300.0
    client.delete(f"/api/reports/{rep_custom['id']}", headers=hdr)

    upd_p = client.put(f"/api/panels/{cbc['id']}", headers=hdr, json={**cbc, "price": 450}).json()
    assert upd_p["price"] == 450.0

    # Verify Doctor-Wise Ledger & Commission Totals (2 patients, net 1000, comm 250)
    ledger = client.get(f"/api/doctors/{doc['id']}/ledger", headers=hdr).json()
    assert ledger["summary"]["total_patients"] == 2
    assert ledger["summary"]["total_net"] == 1000.0
    assert ledger["summary"]["total_commission"] == 250.0
    assert ledger["summary"]["balance_payable"] == 250.0

    # Record partial payout of 100 -> balance payable becomes 150
    p_res = client.post(f"/api/doctors/{doc['id']}/payouts", headers=hdr, json={"amount": 100, "payment_mode": "CASH"})
    assert p_res.status_code == 200
    ledger2 = client.get(f"/api/doctors/{doc['id']}/ledger", headers=hdr).json()
    assert ledger2["summary"]["total_payouts"] == 100.0
    assert ledger2["summary"]["balance_payable"] == 150.0

    # Collect patient due on rep1 (200) -> due becomes 0
    col = client.post(f"/api/reports/{rep1['id']}/collect-due", headers=hdr, json={"amount": 200, "payment_mode": "CASH"}).json()
    assert col["due_amount"] == 0.0
    assert col["paid_amount"] == 600.0

    # Verify PDF endpoint works with ?token= query param
    pdf = client.get(f"/api/reports/{rep1['id']}/pdf?token={tok}")
    assert pdf.status_code == 200
    assert pdf.content.startswith(b"%PDF-")

    # Verify Backup Export & Import into a fresh user
    backup = client.get("/api/backup/export", headers=hdr).json()
    assert len(backup["reports"]) == 2

    reg2 = client.post(
        "/api/auth/register",
        json={"username": "restore_lab", "password": "secret123", "full_name": "R2", "lab_name": "R2 LAB"},
    ).json()
    imp = client.post("/api/backup/import", headers=_auth_headers(reg2["token"]), json=backup).json()
    assert imp["restored_reports"] == 2


def test_live_tcp_hl7_ingestion_for_demo_user(client: TestClient):
    tok = client.post("/api/auth/login", json={"username": "demo", "password": "demo123"}).json()["token"]
    hdr = _auth_headers(tok)

    panels = client.get("/api/panels", headers=hdr).json()
    cbc = next(p for p in panels if p["code"] == "CBC")
    rep = client.post(
        "/api/reports",
        headers=hdr,
        json={"lab_no": "501", "patient_name": "MACHINE TEST", "age_value": 30, "sex": "F", "panel_ids": [cbc["id"]]},
    ).json()

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        test_port = s.getsockname()[1]

    machines = client.get("/api/machines", headers=hdr).json()["machines"]
    hl7_m = next(m for m in machines if m["protocol"] == "HL7_TCP")
    client.put(
        f"/api/machines/{hl7_m['id']}",
        headers=hdr,
        json={
            "name": hl7_m["name"],
            "protocol": "HL7_TCP",
            "host": "127.0.0.1",
            "port": test_port,
            "serial_port": "",
            "baud_rate": 9600,
            "is_enabled": 1,
            "auto_verify": 0,
        },
    )

    hl7_msg = (
        "MSH|^~\\&|MINDRAY|BC3000|LIS|LAB|20261113||ORU^R01|99|P|2.3.1\r"
        "PID|1||501||MACHINE TEST||19960101|F\r"
        "OBR|1|501|501|CBC\r"
        "OBX|1|NM|HGB^Haemoglobin||11.2|gm%|12.0-15.0|L|||F\r"
        "OBX|2|NM|WBC^WBC Count||8200|/cmm|4000-11000|N|||F\r"
    )
    time.sleep(0.3)
    with socket.create_connection(("127.0.0.1", test_port), timeout=5.0) as sock:
        sock.sendall(MLLP_START + hl7_msg.encode("utf-8") + MLLP_END)
        ack = sock.recv(1024)
        assert b"MSA|AA|99" in ack

    time.sleep(0.3)
    updated = client.get(f"/api/reports/{rep['id']}", headers=hdr).json()
    res = updated["panels"][0]["results"]
    hb = next(r for r in res if r["parameter_code"] == "HB")
    wbc = next(r for r in res if r["parameter_code"] == "WBC")
    assert hb["result_value"] == "11.2"
    assert hb["is_abnormal"] == 1
    assert hb["source"] == "MACHINE"
    assert wbc["result_value"] == "8200"


def test_catalog_company_culture_hp_mis_and_utilities(client: TestClient):
    reg = client.post(
        "/api/auth/register",
        json={
            "username": "full_suite_lab",
            "password": "pass1234",
            "full_name": "Main Owner",
            "lab_name": "SUPREME DIAGNOSTICS",
        },
    ).json()
    tok = reg["token"]
    hdr = _auth_headers(tok)

    # 1. Verify full 220+ test catalog provisioned automatically
    panels = client.get("/api/panels", headers=hdr).json()
    assert len(panels) >= 180
    codes = {p["code"] for p in panels}
    for req_code in ("CBC", "WIDAL", "TFT", "HBA1C", "CS_URINE", "HP_BIOPSY", "PS_COMMENTS", "FDP", "HBEAG", "CHG_ECG"):
        assert req_code in codes

    # 2. Company Rate Cards + custom panel pricing
    comp = client.post(
        "/api/companies",
        headers=hdr,
        json={"code": "STAR_TPA", "name": "STAR HEALTH TPA", "discount_percent": 10.0},
    ).json()
    tft = next(p for p in panels if p["code"] == "TFT")
    cs_urine = next(p for p in panels if p["code"] == "CS_URINE")
    hp_biopsy = next(p for p in panels if p["code"] == "HP_BIOPSY")

    client.put(f"/api/companies/{comp['id']}/prices", headers=hdr, json={"panel_prices": {str(tft["id"]): 350.0}})

    # 3. Create Staff Operator & record report under Staff user
    staff = client.post(
        "/api/users/staff",
        headers=hdr,
        json={"username": "op_priya", "full_name": "Priya Operator", "password": "op123", "role": "STAFF"},
    )
    assert staff.status_code == 200
    tok_staff = client.post("/api/auth/login", json={"username": "op_priya", "password": "op123"}).json()["token"]
    hdr_staff = _auth_headers(tok_staff)

    rep_mix = client.post(
        "/api/reports",
        headers=hdr_staff,
        json={
            "patient_name": "CULTURE HP PATIENT",
            "age_value": 40,
            "sex": "F",
            "company_id": comp["id"],
            "panel_ids": [tft["id"], cs_urine["id"], hp_biopsy["id"]],
            "paid_amount": 500,
            "payment_mode": "CASH",
        },
    ).json()
    # Custom price for TFT (350) + 10% disc on CS_URINE (495) + 10% disc on HP_BIOPSY (720) = 1565
    assert rep_mix["gross_amount"] == 1565.0
    assert rep_mix["due_amount"] == 1065.0
    assert rep_mix["created_by_username"] == "op_priya"

    # Update Culture & Histopathology structured JSON + generate PDF
    updated_panels = []
    for rp in rep_mix["panels"]:
        if rp["panel_type"] == "CULTURE":
            rp["culture_data"] = {
                "specimen": "Mid-Stream Urine",
                "gram_stain": "Many pus cells seen",
                "colony_count": "> 1,00,000 CFU/ml",
                "organism": "Escherichia coli",
                "antibiotics": [{"name": "Amikacin (AK)", "sensitivity": "S", "mic": "2"}],
            }
        elif rp["panel_type"] == "HISTOPATHOLOGY":
            rp["narrative_data"] = {
                "specimen": "Endometrial Curettage",
                "clinical_history": "AUB",
                "gross": "Multiple grey-brown tissue bits",
                "microscopic": "Proliferative phase endometrium",
                "impression": "Proliferative Endometrium. Negative for malignancy.",
                "notes": "Clinical correlation advised",
            }
        updated_panels.append(rp)

    upd_mix = client.put(
        f"/api/reports/{rep_mix['id']}",
        headers=hdr,
        json={"panels": updated_panels, "status": "VERIFIED"},
    ).json()
    pdf = client.get(f"/api/reports/{upd_mix['id']}/pdf?token={tok}")
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF-")

    # 4. MIS Reports endpoints
    mis_user = client.get("/api/mis/user_collection", headers=hdr).json()
    assert any(u["username"] == "op_priya" and u["paid_amount"] == 500.0 for u in mis_user["grouped_rows"])
    mis_test = client.get("/api/mis/test_collection", headers=hdr).json()
    assert len(mis_test["grouped_rows"]) >= 3
    mis_due = client.get("/api/mis/due_receive", headers=hdr).json()
    assert mis_due["summary"]["total_due"] == 1065.0
    mis_culture = client.get("/api/mis/culture_reports", headers=hdr).json()
    assert len(mis_culture["rows"]) == 1
    assert "Escherichia coli" in mis_culture["rows"][0]["culture_organisms"]

    # 5. Batch Test Order Arrange + Year End + Delete by Date
    batch_res = client.put(
        "/api/panels/batch-order",
        headers=hdr,
        json={"items": [{"id": tft["id"], "sort_order": 5, "short_name": "TFT-FAST", "price": 480}]},
    )
    assert batch_res.status_code == 200 and batch_res.json()["updated"] == 1

    ye = client.post(
        "/api/utilities/year-end",
        headers=hdr,
        json={"financial_year": "2027-28", "lab_no_prefix": "27-", "reset_lab_no": True},
    ).json()
    assert ye["financial_year"] == "2027-28"
    assert ye["lab_no_prefix"] == "27-"
    assert ye["next_lab_no"] == 1

    iso_today = upd_mix["report_date_iso"]
    del_res = client.post(
        "/api/utilities/delete-by-date",
        headers=hdr,
        json={"from_date": iso_today, "to_date": iso_today},
    ).json()
    assert del_res["deleted_count"] == 1

