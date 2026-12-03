"""Initial seed data: Test Panels, Age/Sex Reference Ranges, Doctors, and Machine Mappings."""

from __future__ import annotations

import json
import sqlite3
from typing import Any, Dict, List, Optional

from backend.database import db_session
from backend.logic import now_iso


WIDAL_COMMENTS = (
    "• These antibodies titre vary with age, socio economic status, urban or rural areas, past infection, vaccination and antibiotic therapy.\n"
    "• Agglutination titres of 1:80 and more are significant and rise in the titres or repetition of the test after a few days will confirm the diagnosis of enteric fever.\n"
    "• Anamnestic Response: Persons who have suffered from enteric infection in the past or who had received TAB vaccine may show appearance of agglutinations in moderate titre when suffering from other unrelated illness.\n"
    "• TAB vaccination: A moderate rise in titre of all three \"H\" agglutinins (S. typhi, S. paratyphi A and S. paratyphi B) simultaneously suggestive of recent TAB vaccination."
)


def _insert_panel(
    conn: sqlite3.Connection,
    *,
    code: str,
    name: str,
    category: str,
    price: float = 0.0,
    has_specimen_line: int = 0,
    default_specimen: str = "",
    default_method: str = "",
    has_interpretation: int = 0,
    interpretation_template: str = "",
    comments_text: str = "",
    end_of_report_text: str = "",
    show_unit_column: int = 1,
    page_break_before: int = 0,
    sort_order: int = 100,
) -> int:
    cur = conn.execute(
        """
        INSERT INTO test_panels (
            code, name, category, price, has_specimen_line, default_specimen, default_method,
            has_interpretation, interpretation_template, comments_text, end_of_report_text,
            show_unit_column, page_break_before, sort_order, is_active
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
        """,
        (
            code,
            name,
            category,
            price,
            has_specimen_line,
            default_specimen,
            default_method,
            has_interpretation,
            interpretation_template,
            comments_text,
            end_of_report_text,
            show_unit_column,
            page_break_before,
            sort_order,
        ),
    )
    return int(cur.lastrowid)


def _insert_param(
    conn: sqlite3.Connection,
    *,
    panel_id: int,
    code: str,
    name: str,
    group_header: str = "",
    unit: str = "",
    input_type: str = "numeric",
    options: Optional[List[str]] = None,
    default_value: str = "",
    formula: str = "",
    decimal_places: int = 2,
    pad_zero: int = 0,
    machine_code: str = "",
    show_normal_range: int = 1,
    sort_order: int = 100,
    ranges: Optional[List[Dict[str, Any]]] = None,
) -> int:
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
            code,
            name,
            group_header,
            unit,
            input_type,
            json.dumps(options or []),
            default_value,
            formula,
            decimal_places,
            pad_zero,
            machine_code,
            show_normal_range,
            sort_order,
        ),
    )
    param_id = int(cur.lastrowid)
    for r in ranges or []:
        conn.execute(
            """
            INSERT INTO reference_ranges (
                parameter_id, sex, age_min_years, age_max_years,
                low_value, high_value, display_text, abnormal_when_not_equal
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                param_id,
                r.get("sex", "ALL"),
                r.get("age_min_years", 0.0),
                r.get("age_max_years", 150.0),
                r.get("low_value"),
                r.get("high_value"),
                r.get("display_text", ""),
                r.get("abnormal_when_not_equal", ""),
            ),
        )
    return param_id


def seed_all_if_empty() -> None:
    with db_session() as conn:
        count = conn.execute("SELECT COUNT(*) FROM test_panels").fetchone()[0]
        if count > 0:
            return

        # Seed default doctors
        for doc_name, qual, hosp in [
            ("RAMESH G", "M.B.B.S., M.D.", "City Hospital"),
            ("SELF", "", ""),
            ("ANIL SHARMA", "M.B.B.S.", "Sharma Clinic"),
        ]:
            conn.execute(
                "INSERT OR IGNORE INTO doctors (name, qualification, hospital) VALUES (?, ?, ?)",
                (doc_name, qual, hosp),
            )

        param_ids_by_code: Dict[str, int] = {}

        # 1. WIDAL TEST (matching Demo PDF page 1)
        widal_id = _insert_panel(
            conn,
            code="WIDAL",
            name="WIDAL TEST",
            category="Serology",
            price=250.0,
            has_specimen_line=1,
            default_specimen="Serum",
            default_method="SLIDE",
            has_interpretation=1,
            interpretation_template="S. Widal Test is Negative",
            comments_text=WIDAL_COMMENTS,
            end_of_report_text="------------ End Of Report",
            show_unit_column=0,
            page_break_before=0,
            sort_order=10,
        )
        widal_opts = ["Nil", "1:20", "1:40", "1:80", "1:160", "1:320", "1:640"]
        _insert_param(
            conn,
            panel_id=widal_id,
            code="TYPHI_O",
            name="S. Typhi Antigen (O)",
            input_type="select",
            options=widal_opts,
            default_value="Nil",
            show_normal_range=0,
            sort_order=10,
            ranges=[{"sex": "ALL", "display_text": "", "abnormal_when_not_equal": "Nil"}],
        )
        _insert_param(
            conn,
            panel_id=widal_id,
            code="TYPHI_H",
            name="S. Typhi Antigen (H)",
            input_type="select",
            options=widal_opts,
            default_value="Nil",
            show_normal_range=0,
            sort_order=20,
            ranges=[{"sex": "ALL", "display_text": "", "abnormal_when_not_equal": "Nil"}],
        )

        # 2. ERYTHROCYTE SEDIMENTATION RATE (ESR)
        esr_id = _insert_panel(
            conn,
            code="ESR",
            name="ERYTHROCYTE SEDIMENTATION RATE (ESR)",
            category="Haematology",
            price=100.0,
            show_unit_column=1,
            page_break_before=0,
            sort_order=20,
        )
        param_ids_by_code["ESR"] = _insert_param(
            conn,
            panel_id=esr_id,
            code="ESR_1HR",
            name="Erythrocyte Sedimentation Rate (1 Hr)",
            unit="mm/Hours",
            input_type="numeric",
            decimal_places=0,
            machine_code="ESR",
            sort_order=10,
            ranges=[
                {"sex": "F", "low_value": 0, "high_value": 20, "display_text": "0 - 20 mm/Hours"},
                {"sex": "M", "low_value": 0, "high_value": 15, "display_text": "0 - 15 mm/Hours"},
                {"sex": "ALL", "low_value": 0, "high_value": 20, "display_text": "0 - 20 mm/Hours"},
            ],
        )

        # 3. HEAMATOLOGY REPORT (CBC - exact match to Demo PDF page 2)
        cbc_id = _insert_panel(
            conn,
            code="CBC",
            name="HEAMATOLOGY REPORT",
            category="Haematology",
            price=400.0,
            show_unit_column=1,
            page_break_before=1,
            sort_order=30,
        )
        cbc_defs = [
            ("HB", "Haemoglobin", "", "gm%", "numeric", [], "", "", 1, 0, "HGB", 10, [
                {"sex": "F", "low_value": 12.0, "high_value": 15.0, "display_text": "12.0 - 15.0 gm%"},
                {"sex": "M", "low_value": 13.0, "high_value": 17.0, "display_text": "13.0 - 17.0 gm%"},
                {"sex": "ALL", "low_value": 12.0, "high_value": 16.0, "display_text": "12.0 - 16.0 gm%"},
            ]),
            ("WBC", "WBC Count", "", "/cmm", "numeric", [], "", "", 0, 0, "WBC", 20, [
                {"sex": "ALL", "low_value": 4000, "high_value": 11000, "display_text": "4000 - 11000 /cmm"},
            ]),
            ("PLT", "Platelet count", "", "lac/cmm", "numeric", [], "", "", 0, 0, "PLT", 30, [
                {"sex": "ALL", "low_value": 150000, "high_value": 450000, "display_text": "150000 - 450000 lac/cmm"},
            ]),
            ("RBC", "RBC COUNT", "", "million/cmm", "numeric", [], "", "", 2, 0, "RBC", 40, [
                {"sex": "F", "low_value": 4.2, "high_value": 5.4, "display_text": "4.2 - 5.4 million/cmm"},
                {"sex": "M", "low_value": 4.7, "high_value": 6.2, "display_text": "4.7 - 6.2 million/cmm"},
                {"sex": "ALL", "low_value": 4.2, "high_value": 5.8, "display_text": "4.2 - 5.8 million/cmm"},
            ]),
            ("PCV", "PCV", "", "%", "numeric", [], "", "", 1, 0, "HCT", 50, [
                {"sex": "F", "low_value": 37, "high_value": 47, "display_text": "37 - 47 %"},
                {"sex": "M", "low_value": 40, "high_value": 54, "display_text": "40 - 54 %"},
                {"sex": "ALL", "low_value": 37, "high_value": 50, "display_text": "37 - 50 %"},
            ]),
            ("MCV", "MCV", "", "fl.", "numeric", [], "", "({PCV} * 10) / {RBC}", 2, 0, "MCV", 60, [
                {"sex": "ALL", "low_value": 80, "high_value": 96, "display_text": "80 - 96 fl."},
            ]),
            ("MCH", "MCH", "", "pg.", "numeric", [], "", "({HB} * 10) / {RBC}", 2, 0, "MCH", 70, [
                {"sex": "ALL", "low_value": 27, "high_value": 31, "display_text": "27 - 31 pg."},
            ]),
            ("MCHC", "MCHC", "", "gm./dl.", "numeric", [], "", "({HB} * 100) / {PCV}", 2, 0, "MCHC", 80, [
                {"sex": "ALL", "low_value": 30, "high_value": 36, "display_text": "30 - 36 gm./dl."},
            ]),
            ("RDW", "R.D.W.", "", "%", "numeric", [], "", "", 1, 0, "RDW-CV", 90, [
                {"sex": "ALL", "low_value": 10, "high_value": 15, "display_text": "10 - 15 %"},
            ]),
            ("NEU", "Neutrophils", "DIFFERENTIAL COUNT", "%", "numeric", [], "", "", 0, 2, "NEU%", 100, [
                {"sex": "ALL", "low_value": 55, "high_value": 70, "display_text": "55 - 70 %"},
            ]),
            ("LYM", "Lymphocytes", "DIFFERENTIAL COUNT", "%", "numeric", [], "", "", 0, 2, "LYM%", 110, [
                {"sex": "ALL", "low_value": 20, "high_value": 40, "display_text": "20 - 40 %"},
            ]),
            ("EOS", "Eosinophils", "DIFFERENTIAL COUNT", "%", "numeric", [], "", "", 0, 2, "EOS%", 120, [
                {"sex": "ALL", "low_value": 1, "high_value": 6, "display_text": "1 - 6 %"},
            ]),
            ("MON", "Monocytes", "DIFFERENTIAL COUNT", "%", "numeric", [], "", "", 0, 2, "MON%", 130, [
                {"sex": "ALL", "low_value": 2, "high_value": 8, "display_text": "2 - 8 %"},
            ]),
            ("BAND", "Band Cell", "DIFFERENTIAL COUNT", "%", "numeric", [], "00", "", 0, 2, "BAND%", 140, [
                {"sex": "ALL", "low_value": 0, "high_value": 5, "display_text": "0 - 5 %"},
            ]),
            ("BAS", "Basophil", "DIFFERENTIAL COUNT", "%", "numeric", [], "00", "", 0, 2, "BAS%", 150, [
                {"sex": "ALL", "low_value": 0, "high_value": 5, "display_text": "0 - 5 %"},
            ]),
            ("PLT_SMEAR", "Platelets In Smear", "DIFFERENTIAL COUNT", "", "select", ["Adequate", "Reduced", "Increased"], "Adequate", "", 0, 0, "", 160, [
                {"sex": "ALL", "display_text": "Adequate", "abnormal_when_not_equal": "Adequate"},
            ]),
            ("PARASITES", "Parasites", "DIFFERENTIAL COUNT", "", "select", [
                "M.P. Not Seen",
                "Ring form of P. Vivax Seen (+)",
                "Ring form of P. Vivax Seen (++)",
                "Ring form of P. Falciparum Seen (+)",
                "Ring form of P. Falciparum Seen (++)",
            ], "M.P. Not Seen", "", 0, 0, "", 170, [
                {"sex": "ALL", "display_text": ".", "abnormal_when_not_equal": "M.P. Not Seen"},
            ]),
        ]
        for (code, name, grp, unit, itype, opts, defv, form, dec, pad, mcode, sorto, rngs) in cbc_defs:
            pid = _insert_param(
                conn,
                panel_id=cbc_id,
                code=code,
                name=name,
                group_header=grp,
                unit=unit,
                input_type=itype,
                options=opts,
                default_value=defv,
                formula=form,
                decimal_places=dec,
                pad_zero=pad,
                machine_code=mcode,
                sort_order=sorto,
                ranges=rngs,
            )
            param_ids_by_code[code] = pid

        # 4. BLOOD SUGAR
        sugar_id = _insert_panel(
            conn,
            code="SUGAR",
            name="BLOOD SUGAR REPORT",
            category="Biochemistry",
            price=150.0,
            sort_order=40,
        )
        for code, name, unit, mcode, low, high, disp, sorto in [
            ("FBS", "Fasting Blood Sugar (FBS)", "mg/dl", "GLU-F", 70, 110, "70 - 110 mg/dl", 10),
            ("PPBS", "Post Prandial Blood Sugar (PPBS)", "mg/dl", "GLU-PP", 70, 140, "70 - 140 mg/dl", 20),
            ("RBS", "Random Blood Sugar (RBS)", "mg/dl", "GLU-R", 70, 140, "70 - 140 mg/dl", 30),
        ]:
            param_ids_by_code[code] = _insert_param(
                conn, panel_id=sugar_id, code=code, name=name, unit=unit, machine_code=mcode,
                decimal_places=1, sort_order=sorto,
                ranges=[{"sex": "ALL", "low_value": low, "high_value": high, "display_text": disp}],
            )

        # 5. LIVER FUNCTION TEST (LFT)
        lft_id = _insert_panel(
            conn,
            code="LFT",
            name="LIVER FUNCTION TEST (LFT)",
            category="Biochemistry",
            price=600.0,
            sort_order=50,
        )
        for code, name, unit, mcode, form, low, high, disp, sorto in [
            ("TBIL", "Bilirubin Total", "mg/dl", "TBIL", "", 0.2, 1.2, "0.2 - 1.2 mg/dl", 10),
            ("DBIL", "Bilirubin Direct", "mg/dl", "DBIL", "", 0.0, 0.3, "0.0 - 0.3 mg/dl", 20),
            ("IBIL", "Bilirubin Indirect", "mg/dl", "IBIL", "{TBIL} - {DBIL}", 0.1, 0.9, "0.1 - 0.9 mg/dl", 30),
            ("SGOT", "SGOT (AST)", "U/L", "AST", "", 5, 40, "5 - 40 U/L", 40),
            ("SGPT", "SGPT (ALT)", "U/L", "ALT", "", 5, 45, "5 - 45 U/L", 50),
            ("ALP", "Alkaline Phosphatase", "U/L", "ALP", "", 40, 130, "40 - 130 U/L", 60),
            ("TP", "Total Protein", "gm/dl", "TP", "", 6.0, 8.3, "6.0 - 8.3 gm/dl", 70),
            ("ALB", "Albumin", "gm/dl", "ALB", "", 3.5, 5.2, "3.5 - 5.2 gm/dl", 80),
            ("GLOB", "Globulin", "gm/dl", "GLOB", "{TP} - {ALB}", 2.0, 3.5, "2.0 - 3.5 gm/dl", 90),
        ]:
            param_ids_by_code[code] = _insert_param(
                conn, panel_id=lft_id, code=code, name=name, unit=unit, machine_code=mcode,
                formula=form, decimal_places=2, sort_order=sorto,
                ranges=[{"sex": "ALL", "low_value": low, "high_value": high, "display_text": disp}],
            )

        # 6. KIDNEY FUNCTION TEST (KFT)
        kft_id = _insert_panel(
            conn,
            code="KFT",
            name="KIDNEY FUNCTION TEST (KFT / RFT)",
            category="Biochemistry",
            price=550.0,
            sort_order=60,
        )
        for code, name, unit, mcode, rngs, sorto in [
            ("UREA", "Blood Urea", "mg/dl", "UREA", [{"sex": "ALL", "low_value": 15, "high_value": 45, "display_text": "15 - 45 mg/dl"}], 10),
            ("CREAT", "Serum Creatinine", "mg/dl", "CREA", [
                {"sex": "M", "low_value": 0.7, "high_value": 1.3, "display_text": "0.7 - 1.3 mg/dl"},
                {"sex": "F", "low_value": 0.6, "high_value": 1.1, "display_text": "0.6 - 1.1 mg/dl"},
                {"sex": "ALL", "low_value": 0.6, "high_value": 1.3, "display_text": "0.6 - 1.3 mg/dl"},
            ], 20),
            ("UA", "Serum Uric Acid", "mg/dl", "UA", [
                {"sex": "M", "low_value": 3.5, "high_value": 7.2, "display_text": "3.5 - 7.2 mg/dl"},
                {"sex": "F", "low_value": 2.6, "high_value": 6.0, "display_text": "2.6 - 6.0 mg/dl"},
                {"sex": "ALL", "low_value": 2.6, "high_value": 7.2, "display_text": "2.6 - 7.2 mg/dl"},
            ], 30),
            ("NA", "Serum Sodium (Na+)", "mmol/L", "NA", [{"sex": "ALL", "low_value": 135, "high_value": 145, "display_text": "135 - 145 mmol/L"}], 40),
            ("K", "Serum Potassium (K+)", "mmol/L", "K", [{"sex": "ALL", "low_value": 3.5, "high_value": 5.1, "display_text": "3.5 - 5.1 mmol/L"}], 50),
        ]:
            param_ids_by_code[code] = _insert_param(
                conn, panel_id=kft_id, code=code, name=name, unit=unit, machine_code=mcode,
                decimal_places=2, sort_order=sorto, ranges=rngs,
            )

        # 7. LIPID PROFILE
        lipid_id = _insert_panel(
            conn,
            code="LIPID",
            name="LIPID PROFILE",
            category="Biochemistry",
            price=500.0,
            sort_order=70,
        )
        for code, name, unit, mcode, form, low, high, disp, sorto in [
            ("CHOL", "Total Cholesterol", "mg/dl", "CHOL", "", 0, 200, "Desirable < 200 mg/dl", 10),
            ("TRIG", "Triglycerides", "mg/dl", "TG", "", 0, 150, "Normal < 150 mg/dl", 20),
            ("HDL", "HDL Cholesterol", "mg/dl", "HDL", "", 40, 60, "40 - 60 mg/dl", 30),
            ("VLDL", "VLDL Cholesterol", "mg/dl", "VLDL", "{TRIG} / 5", 5, 30, "5 - 30 mg/dl", 40),
            ("LDL", "LDL Cholesterol", "mg/dl", "LDL", "{CHOL} - {HDL} - ({TRIG} / 5)", 0, 100, "Optimal < 100 mg/dl", 50),
        ]:
            param_ids_by_code[code] = _insert_param(
                conn, panel_id=lipid_id, code=code, name=name, unit=unit, machine_code=mcode,
                formula=form, decimal_places=1, sort_order=sorto,
                ranges=[{"sex": "ALL", "low_value": low, "high_value": high, "display_text": disp}],
            )

        # Seed Default Machines (1 HL7 TCP Hematology + 1 ASTM TCP Biochemistry + 1 Serial RS-232)
        now = now_iso()
        cur = conn.execute(
            """
            INSERT INTO machines (name, protocol, host, port, serial_port, baud_rate, is_enabled, auto_verify, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            ("Mindray CBC Analyzer (HL7 TCP)", "HL7_TCP", "0.0.0.0", 5100, "", 9600, 1, 0, now),
        )
        hl7_machine_id = int(cur.lastrowid)

        conn.execute(
            """
            INSERT INTO machines (name, protocol, host, port, serial_port, baud_rate, is_enabled, auto_verify, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            ("Biochemistry / Hematology (ASTM TCP)", "ASTM_TCP", "0.0.0.0", 5200, "", 9600, 1, 0, now),
        )
        conn.execute(
            """
            INSERT INTO machines (name, protocol, host, port, serial_port, baud_rate, is_enabled, auto_verify, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            ("Serial Analyzer (RS-232 COM)", "ASTM_SERIAL", "0.0.0.0", 0, "COM3", 9600, 0, 0, now),
        )

        # Global parameter mappings for common machine codes (Mindray/Sysmex/Erba/Horiba aliases)
        alias_map = {
            "HGB": "HB", "HB": "HB",
            "WBC": "WBC",
            "PLT": "PLT",
            "RBC": "RBC",
            "HCT": "PCV", "PCV": "PCV",
            "MCV": "MCV",
            "MCH": "MCH",
            "MCHC": "MCHC",
            "RDW-CV": "RDW", "RDW": "RDW", "RDW_CV": "RDW",
            "NEU%": "NEU", "NEUT%": "NEU", "NEU": "NEU",
            "LYM%": "LYM", "LYMPH%": "LYM", "LYM": "LYM",
            "EOS%": "EOS", "EO%": "EOS", "EOS": "EOS",
            "MON%": "MON", "MONO%": "MON", "MON": "MON",
            "BAS%": "BAS", "BASO%": "BAS", "BAS": "BAS",
            "ESR": "ESR_1HR" if "ESR_1HR" in param_ids_by_code else "ESR",
            "TBIL": "TBIL", "DBIL": "DBIL", "AST": "SGOT", "SGOT": "SGOT", "ALT": "SGPT", "SGPT": "SGPT",
            "ALP": "ALP", "TP": "TP", "ALB": "ALB", "UREA": "UREA", "CREA": "CREAT", "CREAT": "CREAT",
            "UA": "UA", "CHOL": "CHOL", "TG": "TRIG", "HDL": "HDL", "LDL": "LDL",
            "GLU": "RBS", "GLU-F": "FBS", "GLU-PP": "PPBS",
        }
        for mcode, pcode in alias_map.items():
            pid = param_ids_by_code.get(pcode)
            if pid:
                conn.execute(
                    "INSERT OR IGNORE INTO machine_param_mappings (machine_id, machine_code, parameter_id) VALUES (NULL, ?, ?)",
                    (mcode, pid),
                )
        # Also add machine-specific mapping example for Mindray HL7
        for mcode, pcode in [("HGB", "HB"), ("WBC", "WBC"), ("PLT", "PLT"), ("RBC", "RBC"), ("HCT", "PCV")]:
            pid = param_ids_by_code.get(pcode)
            if pid:
                conn.execute(
                    "INSERT OR IGNORE INTO machine_param_mappings (machine_id, machine_code, parameter_id) VALUES (?, ?, ?)",
                    (hl7_machine_id, mcode, pid),
                )
