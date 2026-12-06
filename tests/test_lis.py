"""End-to-end automated verification for Dynamic Laboratory Information System (LIS)."""

from __future__ import annotations

import os
import socket
import tempfile
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Point tests to an isolated temporary SQLite database
_TMP_DIR = tempfile.mkdtemp(prefix="lis_test_")
os.environ["LAB_DATA_DIR"] = _TMP_DIR
os.environ["LAB_DB_PATH"] = str(Path(_TMP_DIR) / "test_lab.db")

from backend.main import app  # noqa: E402
from backend.machine_bridge.parsers import MLLP_END, MLLP_START, parse_astm_message, parse_hl7_message  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_health_and_clean_patient_list(client: TestClient):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["ok"] is True

    # Verify zero static patients are seeded by default, while panels and gender ranges exist
    assert client.get("/api/reports").json() == []
    panels = client.get("/api/panels").json()
    cbc = next(p for p in panels if p["code"] == "CBC")

    # Verify Male vs Female dynamic range assignment on newly created dynamic patients
    r_f = client.post("/api/reports", json={"patient_name": "TEST FEMALE", "age_value": 16, "sex": "F", "panel_ids": [cbc["id"]]}).json()
    r_m = client.post("/api/reports", json={"patient_name": "TEST MALE", "age_value": 48, "sex": "M", "panel_ids": [cbc["id"]]}).json()
    hb_f = next(x for x in r_f["panels"][0]["results"] if x["parameter_code"] == "HB")
    hb_m = next(x for x in r_m["panels"][0]["results"] if x["parameter_code"] == "HB")
    assert hb_f["normal_range_text"] == "12.0 - 15.0 gm%"
    assert hb_m["normal_range_text"] == "13.0 - 17.0 gm%"


def test_dynamic_test_creation_auto_calc_and_pdf(client: TestClient):
    # Create a custom dynamic test panel
    p_resp = client.post(
        "/api/panels",
        json={
            "code": "THYROID",
            "name": "THYROID PROFILE",
            "category": "Endocrinology",
            "price": 500,
            "parameters": [
                {
                    "code": "TSH",
                    "name": "Thyroid Stimulating Hormone (TSH)",
                    "unit": "uIU/ml",
                    "machine_code": "TSH",
                    "reference_ranges": [
                        {"sex": "ALL", "low_value": 0.4, "high_value": 4.2, "display_text": "0.4 - 4.2 uIU/ml"}
                    ],
                }
            ],
        },
    )
    assert p_resp.status_code == 200
    thyroid_panel = p_resp.json()

    panels = client.get("/api/panels").json()
    cbc_panel = next(p for p in panels if p["code"] == "CBC")

    # Create a new patient report selecting CBC + custom Thyroid panel
    c_resp = client.post(
        "/api/reports",
        json={
            "lab_no": "101",
            "patient_name": "SUNITA DEVI",
            "age_value": 34,
            "age_unit": "YEAR",
            "sex": "F",
            "ref_doctor": "RAMESH G",
            "panel_ids": [cbc_panel["id"], thyroid_panel["id"]],
        },
    )
    assert c_resp.status_code == 200
    rep = c_resp.json()
    assert rep["lab_no"] == "101"

    # Update Hb, RBC, PCV and trigger auto-calculation of MCV, MCH, MCHC
    cbc_rp = next(p for p in rep["panels"] if p["panel_id"] == cbc_panel["id"])
    hb_rr = next(r for r in cbc_rp["results"] if r["parameter_code"] == "HB")
    rbc_rr = next(r for r in cbc_rp["results"] if r["parameter_code"] == "RBC")
    pcv_rr = next(r for r in cbc_rp["results"] if r["parameter_code"] == "PCV")

    u_resp = client.put(
        f"/api/reports/{rep['id']}",
        json={
            "auto_calculate": True,
            "panels": [
                {
                    "id": cbc_rp["id"],
                    "results": [
                        {"id": hb_rr["id"], "result_value": "12.1"},
                        {"id": rbc_rr["id"], "result_value": "3.42"},
                        {"id": pcv_rr["id"], "result_value": "34.7"},
                    ],
                }
            ],
        },
    )
    assert u_resp.status_code == 200
    updated = u_resp.json()
    u_cbc = next(p for p in updated["panels"] if p["panel_id"] == cbc_panel["id"])
    mcv = next(r for r in u_cbc["results"] if r["parameter_code"] == "MCV")
    mch = next(r for r in u_cbc["results"] if r["parameter_code"] == "MCH")
    mchc = next(r for r in u_cbc["results"] if r["parameter_code"] == "MCHC")
    assert mcv["result_value"] == "101.46"
    assert mcv["is_abnormal"] == 1
    assert mch["result_value"] == "35.38"
    assert mchc["result_value"] == "34.87"

    # Generate PDF for report 101
    pdf_resp = client.get(f"/api/reports/{rep['id']}/pdf")
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert pdf_resp.content.startswith(b"%PDF-")


def test_hl7_astm_parsers_and_live_tcp_machine_ingestion(client: TestClient):
    hl7_msg = (
        "MSH|^~\\&|MINDRAY|BC3000|LIS|LAB|20261113||ORU^R01|99|P|2.3.1\r"
        "PID|1||101||SUNITA DEVI||19920101|F\r"
        "OBR|1|101|101|CBC\r"
        "OBX|1|NM|WBC^WBC Count||8200|/cmm|4000-11000|N|||F\r"
        "OBX|2|NM|PLT^Platelet count||220000|lac/cmm|150000-450000|N|||F\r"
        "OBX|3|NM|TSH^TSH||6.8|uIU/ml|0.4-4.2|H|||F\r"
    )
    parsed = parse_hl7_message(hl7_msg)
    assert parsed.sample_id == "101"
    assert parsed.results["WBC"] == "8200"
    assert parsed.results["TSH"] == "6.8"

    astm_msg = (
        "H|\\^&|||ERBA|||||||P|1\n"
        "O|1|101||^^^LFT\n"
        "R|1|^^^TBIL|1.9|mg/dl\n"
        "L|1|N\n"
    )
    ap = parse_astm_message(astm_msg)
    assert ap.sample_id == "101"
    assert ap.results["TBIL"] == "1.9"

    # Bind a dedicated free port for the test HL7 listener so it never collides with a running server
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        test_port = s.getsockname()[1]

    machines = client.get("/api/machines").json()["machines"]
    hl7_m = next(m for m in machines if m["protocol"] == "HL7_TCP")
    client.put(
        f"/api/machines/{hl7_m['id']}",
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

    # Send real MLLP TCP packet to the running HL7 listener on test_port
    time.sleep(0.3)
    with socket.create_connection(("127.0.0.1", test_port), timeout=5.0) as sock:
        sock.sendall(MLLP_START + hl7_msg.encode("utf-8") + MLLP_END)
        ack = sock.recv(1024)
        assert b"MSA|AA|99" in ack

    # Wait briefly for DB commit and verify patient report 101 was auto-filled by machine
    time.sleep(0.3)
    rep101 = client.get("/api/reports/by-lab/101").json()
    all_res = [r for p in rep101["panels"] for r in p["results"]]
    wbc = next(r for r in all_res if r["parameter_code"] == "WBC")
    tsh = next(r for r in all_res if r["parameter_code"] == "TSH")
    assert wbc["result_value"] == "8200"
    assert wbc["source"] == "MACHINE"
    assert tsh["result_value"] == "6.8"
    assert tsh["is_abnormal"] == 1
