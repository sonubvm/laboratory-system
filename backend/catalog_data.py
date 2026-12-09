"""Comprehensive Indian Diagnostic Laboratory Master Catalog (130+ Tests, Profiles, Culture & Histopathology)."""

from __future__ import annotations

from typing import Any, Dict, List

DEFAULT_MICROBIOLOGY_ITEMS: List[tuple[str, str, str, int]] = [
    # Organisms
    ("ORGANISM", "No pathogenic organism isolated after 48 hrs incubation", "STERILE", 10),
    ("ORGANISM", "No growth seen after 48 hrs aerobic incubation", "NOGROWTH", 20),
    ("ORGANISM", "Escherichia coli", "ECOLI", 30),
    ("ORGANISM", "Staphylococcus aureus", "SAUR", 40),
    ("ORGANISM", "Klebsiella pneumoniae", "KLEB", 50),
    ("ORGANISM", "Pseudomonas aeruginosa", "PSEU", 60),
    ("ORGANISM", "Enterococcus faecalis", "ENT", 70),
    ("ORGANISM", "Proteus mirabilis", "PROT", 80),
    ("ORGANISM", "Salmonella typhi", "STYPHI", 90),
    ("ORGANISM", "Acinetobacter baumannii", "ACIN", 100),
    ("ORGANISM", "Streptococcus pyogenes", "STREP", 110),
    ("ORGANISM", "Candida albicans", "CAND", 120),
    ("ORGANISM", "Normal commensal flora grown", "COMM", 130),
    # Specimens
    ("SPECIMEN", "Mid-Stream Urine", "URINE", 10),
    ("SPECIMEN", "Whole Blood (BACTEC)", "BLOOD", 20),
    ("SPECIMEN", "Pus / Wound Swab", "PUS", 30),
    ("SPECIMEN", "Sputum", "SPUTUM", 40),
    ("SPECIMEN", "Throat Swab", "THROAT", 50),
    ("SPECIMEN", "Stool", "STOOL", 60),
    ("SPECIMEN", "High Vaginal Swab", "HVS", 70),
    ("SPECIMEN", "Body Fluid / CSF", "FLUID", 80),
    # Colony Counts
    ("COLONY_COUNT", "> 1,00,000 CFU/ml (Significant Bacteriuria)", "100K", 10),
    ("COLONY_COUNT", "10,000 - 1,00,000 CFU/ml", "10K", 20),
    ("COLONY_COUNT", "< 10,000 CFU/ml", "LT10K", 30),
    ("COLONY_COUNT", "Heavy Growth", "HEAVY", 40),
    ("COLONY_COUNT", "Moderate Growth", "MOD", 50),
    ("COLONY_COUNT", "Scanty Growth", "SCANTY", 60),
    ("COLONY_COUNT", "No Growth", "NONE", 70),
    # Antibiotics
    ("ANTIBIOTIC", "Amikacin (AK)", "AK", 10),
    ("ANTIBIOTIC", "Amoxicillin + Clavulanic Acid (AMC)", "AMC", 20),
    ("ANTIBIOTIC", "Ampicillin (AMP)", "AMP", 30),
    ("ANTIBIOTIC", "Azithromycin (AZM)", "AZM", 40),
    ("ANTIBIOTIC", "Cefepime (CPM)", "CPM", 50),
    ("ANTIBIOTIC", "Cefixime (CFM)", "CFM", 60),
    ("ANTIBIOTIC", "Cefotaxime (CTX)", "CTX", 70),
    ("ANTIBIOTIC", "Ceftazidime (CAZ)", "CAZ", 80),
    ("ANTIBIOTIC", "Ceftriaxone (CTR)", "CTR", 90),
    ("ANTIBIOTIC", "Cefuroxime (CXM)", "CXM", 100),
    ("ANTIBIOTIC", "Ciprofloxacin (CIP)", "CIP", 110),
    ("ANTIBIOTIC", "Clindamycin (CD)", "CD", 120),
    ("ANTIBIOTIC", "Cotrimoxazole (COT)", "COT", 130),
    ("ANTIBIOTIC", "Doxycycline (DOX)", "DOX", 140),
    ("ANTIBIOTIC", "Erythromycin (ERY)", "ERY", 150),
    ("ANTIBIOTIC", "Gentamicin (GEN)", "GEN", 160),
    ("ANTIBIOTIC", "Imipenem (IPM)", "IPM", 170),
    ("ANTIBIOTIC", "Levofloxacin (LEV)", "LEV", 180),
    ("ANTIBIOTIC", "Linezolid (LZ)", "LZ", 190),
    ("ANTIBIOTIC", "Meropenem (MRP)", "MRP", 200),
    ("ANTIBIOTIC", "Nitrofurantoin (NIT)", "NIT", 210),
    ("ANTIBIOTIC", "Norfloxacin (NX)", "NX", 220),
    ("ANTIBIOTIC", "Ofloxacin (OFX)", "OFX", 230),
    ("ANTIBIOTIC", "Piperacillin + Tazobactam (PIT)", "PIT", 240),
    ("ANTIBIOTIC", "Vancomycin (VA)", "VA", 250),
]

DEFAULT_COMPANIES: List[tuple[str, str, float, int]] = [
    ("GENERAL", "GENERAL (Walk-In Standard Rate)", 0.0, 1),
    ("CORPORATE", "CORPORATE / TPA RATE CARD", 10.0, 0),
    ("CGHS", "CGHS / ESI / GOVT PANEL", 15.0, 0),
]


def _p(
    code: str,
    name: str,
    unit: str = "",
    low: float | None = None,
    high: float | None = None,
    disp: str = "",
    *,
    grp: str = "",
    itype: str = "numeric",
    opts: List[str] | None = None,
    defv: str = "",
    formula: str = "",
    dec: int = 2,
    mcode: str = "",
    ranges: List[Dict[str, Any]] | None = None,
    show_nr: int = 1,
) -> Dict[str, Any]:
    rr = ranges
    if rr is None:
        if low is not None or high is not None or disp:
            dtxt = disp or (f"{low if low is not None else ''} - {high if high is not None else ''} {unit}".strip())
            rr = [{"sex": "ALL", "low_value": low, "high_value": high, "display_text": dtxt}]
        else:
            rr = []
    return {
        "code": code,
        "name": name,
        "group_header": grp,
        "unit": unit,
        "input_type": itype,
        "options": opts or [],
        "default_value": defv,
        "formula": formula,
        "decimal_places": dec,
        "machine_code": mcode,
        "show_normal_range": show_nr,
        "reference_ranges": rr,
    }


def _qual(code: str, name: str, normal_val: str = "Negative", opts: List[str] | None = None, grp: str = "", unit: str = "") -> Dict[str, Any]:
    options = opts or ["Negative", "Positive"]
    return _p(
        code,
        name,
        unit,
        itype="select",
        opts=options,
        defv=normal_val,
        grp=grp,
        ranges=[{"sex": "ALL", "display_text": normal_val, "abnormal_when_not_equal": normal_val}],
    )


def _hp_panel(code: str, short_name: str, name: str, specimen: str, price: float, sort_order: int, diagnosis_hint: str = "") -> Dict[str, Any]:
    return {
        "code": code,
        "short_name": short_name,
        "name": name,
        "category": "Histopathology & Cytology",
        "panel_type": "HISTOPATHOLOGY",
        "price": price,
        "has_specimen_line": 1,
        "default_specimen": specimen,
        "default_method": "H & E Stain / Histopathology",
        "show_unit_column": 0,
        "page_break_before": 1,
        "sort_order": sort_order,
        "narrative_template": {
            "specimen": specimen,
            "clinical_history": "",
            "gross": "Received tissue specimen in 10% neutral buffered formalin. Cut sections representative.",
            "microscopic": "Sections studied show representative histological architecture.",
            "impression": diagnosis_hint or "No evidence of malignancy in sections examined.",
            "notes": "Clinical correlation suggested.",
        },
        "parameters": [],
    }


def _culture_panel(code: str, short_name: str, name: str, specimen: str, price: float, sort_order: int) -> Dict[str, Any]:
    return {
        "code": code,
        "short_name": short_name,
        "name": name,
        "category": "Microbiology & Culture",
        "panel_type": "CULTURE",
        "price": price,
        "has_specimen_line": 1,
        "default_specimen": specimen,
        "default_method": "Aerobic Culture & Kirby-Bauer Disc Diffusion",
        "show_unit_column": 0,
        "page_break_before": 1,
        "sort_order": sort_order,
        "parameters": [],
    }


def _narrative_panel(code: str, short_name: str, name: str, category: str, specimen: str, default_impression: str, price: float, sort_order: int) -> Dict[str, Any]:
    return {
        "code": code,
        "short_name": short_name,
        "name": name,
        "category": category,
        "panel_type": "NARRATIVE",
        "price": price,
        "has_specimen_line": 1 if specimen else 0,
        "default_specimen": specimen,
        "default_method": "Standard Clinical Method",
        "show_unit_column": 0,
        "page_break_before": 0,
        "sort_order": sort_order,
        "narrative_template": {
            "specimen": specimen,
            "clinical_history": "",
            "gross": "",
            "microscopic": "",
            "impression": default_impression,
            "notes": "",
        },
        "parameters": [],
    }


def get_full_catalog_panels() -> List[Dict[str, Any]]:
    """Return every pathology panel, profile, culture, histopathology, and charge template from the reference catalog."""
    panels: List[Dict[str, Any]] = [
        # ---- HAEMATOLOGY & COAGULATION ----
        {
            "code": "HB_ONLY", "short_name": "HB", "name": "HAEMOGLOBIN (Hb)", "category": "Haematology", "price": 100.0, "sort_order": 35,
            "parameters": [_p("HB_VAL", "Haemoglobin (Hb)", "gm%", mcode="HGB", dec=1, ranges=[
                {"sex": "F", "low_value": 12.0, "high_value": 15.0, "display_text": "12.0 - 15.0 gm%"},
                {"sex": "M", "low_value": 13.0, "high_value": 17.0, "display_text": "13.0 - 17.0 gm%"},
                {"sex": "ALL", "low_value": 12.0, "high_value": 16.0, "display_text": "12.0 - 16.0 gm%"},
            ])],
        },
        {
            "code": "PLT_ONLY", "short_name": "PLT", "name": "PLATELET COUNT", "category": "Haematology", "price": 120.0, "sort_order": 36,
            "parameters": [_p("PLT_CNT", "Platelet Count", "/cmm", 150000, 450000, "150000 - 450000 /cmm", dec=0, mcode="PLT")],
        },
        {
            "code": "PCV_ONLY", "short_name": "PCV", "name": "PACKED CELL VOLUME (PCV / HCT)", "category": "Haematology", "price": 100.0, "sort_order": 37,
            "parameters": [_p("PCV_VAL", "Packed Cell Volume (PCV)", "%", 37, 50, "37 - 50 %", dec=1, mcode="HCT")],
        },
        {
            "code": "RBC_IND", "short_name": "INDICES", "name": "RED CELL INDICES (MCV, MCH, MCHC)", "category": "Haematology", "price": 180.0, "sort_order": 38,
            "parameters": [
                _p("RCI_RBC", "RBC Count", "million/cmm", 4.2, 5.8, "4.2 - 5.8 million/cmm", dec=2),
                _p("RCI_PCV", "PCV / Haematocrit", "%", 37, 50, "37 - 50 %", dec=1),
                _p("RCI_HB", "Haemoglobin", "gm%", 12.0, 16.0, "12.0 - 16.0 gm%", dec=1),
                _p("RCI_MCV", "MCV", "fl", 80, 96, "80 - 96 fl", formula="({RCI_PCV} * 10) / {RCI_RBC}", dec=2),
                _p("RCI_MCH", "MCH", "pg", 27, 31, "27 - 31 pg", formula="({RCI_HB} * 10) / {RCI_RBC}", dec=2),
                _p("RCI_MCHC", "MCHC", "gm/dl", 30, 36, "30 - 36 gm/dl", formula="({RCI_HB} * 100) / {RCI_PCV}", dec=2),
            ],
        },
        {
            "code": "CBC_MP", "short_name": "CBC+MP", "name": "CBC WITH MALARIAL PARASITE (CBC MP)", "category": "Haematology", "price": 450.0, "page_break_before": 1, "sort_order": 41,
            "parameters": [
                _p("CM_HB", "Haemoglobin", "gm%", 12.0, 16.0, "12.0 - 16.0 gm%", dec=1),
                _p("CM_WBC", "Total WBC Count", "/cmm", 4000, 11000, "4000 - 11000 /cmm", dec=0),
                _p("CM_PLT", "Platelet Count", "/cmm", 150000, 450000, "150000 - 450000 /cmm", dec=0),
                _p("CM_RBC", "RBC Count", "million/cmm", 4.2, 5.8, "4.2 - 5.8 million/cmm", dec=2),
                _qual("CM_MP", "Malarial Parasite (Smear)", "MP Not Seen", ["MP Not Seen", "P. Vivax Seen (+)", "P. Vivax Seen (++)", "P. Falciparum Seen (+)", "P. Falciparum Seen (++)"]),
            ],
        },
        {
            "code": "CBC_MP_ESR", "short_name": "CBC+MP+ESR", "name": "COMPLETE BLOOD COUNT WITH MP & ESR", "category": "Haematology", "price": 500.0, "page_break_before": 1, "sort_order": 42,
            "parameters": [
                _p("CME_HB", "Haemoglobin", "gm%", 12.0, 16.0, "12.0 - 16.0 gm%", dec=1),
                _p("CME_WBC", "Total WBC Count", "/cmm", 4000, 11000, "4000 - 11000 /cmm", dec=0),
                _p("CME_PLT", "Platelet Count", "/cmm", 150000, 450000, "150000 - 450000 /cmm", dec=0),
                _p("CME_ESR", "ESR (1st Hour)", "mm/Hr", 0, 20, "0 - 20 mm/Hr", dec=0),
                _qual("CME_MP", "Malarial Parasite", "MP Not Seen", ["MP Not Seen", "P. Vivax Seen (+)", "P. Falciparum Seen (+)"]),
            ],
        },
        {
            "code": "BLOOD_GROUP", "short_name": "BG+RH", "name": "BLOOD GROUP & RH TYPING", "category": "Haematology", "price": 100.0, "sort_order": 43,
            "parameters": [
                _p("BG_ABO", "ABO Blood Group", "", itype="select", opts=["A", "B", "AB", "O"], defv="O", show_nr=0),
                _p("BG_RH", "Rh (D) Typing", "", itype="select", opts=["Positive", "Negative"], defv="Positive", show_nr=0),
            ],
        },
        {
            "code": "RETIC", "short_name": "RETIC", "name": "RETICULOCYTE COUNT", "category": "Haematology", "price": 200.0, "sort_order": 44,
            "parameters": [_p("RETIC_PCT", "Reticulocyte Count", "%", 0.5, 2.5, "0.5 - 2.5 %", dec=1)],
        },
        {
            "code": "AEC", "short_name": "AEC", "name": "ABSOLUTE EOSINOPHIL COUNT (AEC)", "category": "Haematology", "price": 150.0, "sort_order": 45,
            "parameters": [_p("AEC_VAL", "Absolute Eosinophil Count", "/cmm", 40, 440, "40 - 440 /cmm", dec=0)],
        },
        {
            "code": "ANC_COUNT", "short_name": "ANC", "name": "ABSOLUTE NEUTROPHIL COUNT (ANC)", "category": "Haematology", "price": 150.0, "sort_order": 46,
            "parameters": [_p("ANC_VAL", "Absolute Neutrophil Count", "/cmm", 1800, 7700, "1800 - 7700 /cmm", dec=0)],
        },
        {
            "code": "BT_CT", "short_name": "BT/CT", "name": "BLEEDING TIME & CLOTTING TIME (BT / CT)", "category": "Coagulation", "price": 120.0, "sort_order": 47,
            "parameters": [
                _p("BT_MIN", "Bleeding Time (Duke Method)", "min", 1.0, 5.0, "1.0 - 5.0 min", dec=1),
                _p("CT_MIN", "Clotting Time (Capillary Method)", "min", 3.0, 8.0, "3.0 - 8.0 min", dec=1),
            ],
        },
        {
            "code": "PT_INR", "short_name": "PT/INR", "name": "PROTHROMBIN TIME (PT / INR)", "category": "Coagulation", "price": 300.0, "sort_order": 48,
            "parameters": [
                _p("PT_PAT", "Patient Prothrombin Time", "Sec", 11.0, 15.0, "11.0 - 15.0 Sec", dec=1),
                _p("PT_CTRL", "Control Time", "Sec", 11.0, 14.0, "11.0 - 14.0 Sec", defv="13.0", dec=1),
                _p("PT_INR", "I.N.R. (International Normalized Ratio)", "", 0.8, 1.2, "0.8 - 1.2 (Therapeutic: 2.0-3.0)", formula="({PT_PAT} / {PT_CTRL}) ** 1.1", dec=2),
            ],
        },
        {
            "code": "APTT", "short_name": "APTT", "name": "ACTIVATED PARTIAL THROMBOPLASTIN TIME (APTT)", "category": "Coagulation", "price": 400.0, "sort_order": 49,
            "parameters": [
                _p("APTT_PAT", "Patient APTT", "Sec", 25.0, 36.0, "25.0 - 36.0 Sec", dec=1),
                _p("APTT_CTRL", "Control APTT", "Sec", 26.0, 35.0, "26.0 - 35.0 Sec", defv="30.0", dec=1),
            ],
        },
        {
            "code": "COAG_PROFILE", "short_name": "COAG", "name": "COAGULATION PROFILE (PT, INR, APTT, BT/CT)", "category": "Coagulation", "price": 750.0, "sort_order": 50,
            "parameters": [
                _p("CG_PT", "Prothrombin Time (PT)", "Sec", 11.0, 15.0, "11.0 - 15.0 Sec", dec=1),
                _p("CG_INR", "INR", "", 0.8, 1.2, "0.8 - 1.2", dec=2),
                _p("CG_APTT", "APTT", "Sec", 25.0, 36.0, "25.0 - 36.0 Sec", dec=1),
                _p("CG_BT", "Bleeding Time", "min", 1.0, 5.0, "1.0 - 5.0 min", dec=1),
                _p("CG_CT", "Clotting Time", "min", 3.0, 8.0, "3.0 - 8.0 min", dec=1),
            ],
        },
        {
            "code": "DDIMER", "short_name": "D-DIMER", "name": "D-DIMER (QUANTITATIVE)", "category": "Coagulation", "price": 1200.0, "sort_order": 51,
            "parameters": [_p("DDIM_VAL", "D-Dimer Level", "ng/ml FEU", 0, 500, "< 500 ng/ml FEU", dec=1)],
        },
        {
            "code": "FIBRINOGEN", "short_name": "FIBRIN", "name": "PLASMA FIBRINOGEN", "category": "Coagulation", "price": 650.0, "sort_order": 52,
            "parameters": [_p("FIB_VAL", "Fibrinogen", "mg/dl", 200, 400, "200 - 400 mg/dl", dec=1)],
        },
        {
            "code": "LUPUS", "short_name": "LAC", "name": "LUPUS ANTICOAGULANT (LAC)", "category": "Coagulation", "price": 1400.0, "sort_order": 53,
            "parameters": [
                _p("LAC_SCR", "dRVVT Screen Time", "Sec", 30.0, 45.0, "30.0 - 45.0 Sec", dec=1),
                _qual("LAC_RES", "Lupus Anticoagulant Impression", "Negative", ["Negative", "Weakly Positive", "Positive"]),
            ],
        },
        {
            "code": "DCT", "short_name": "DCT", "name": "DIRECT COOMB'S TEST (DCT)", "category": "Haematology", "price": 350.0, "sort_order": 54,
            "parameters": [_qual("DCT_RES", "Direct Antiglobulin (Coomb's) Test", "Negative", ["Negative", "Positive (+)", "Positive (++)", "Positive (+++)"])],
        },
        {
            "code": "ICT", "short_name": "ICT", "name": "INDIRECT COOMB'S TEST (ICT)", "category": "Haematology", "price": 400.0, "sort_order": 55,
            "parameters": [_qual("ICT_RES", "Indirect Antiglobulin (Coomb's) Test", "Negative", ["Negative", "Positive (+)", "Positive (++)"])],
        },
        {
            "code": "SICKLING", "short_name": "SICKLE", "name": "SICKLING TEST (SODIUM METABISULPHITE)", "category": "Haematology", "price": 200.0, "sort_order": 56,
            "parameters": [_qual("SICK_RES", "Sickle Cell Preparation", "Negative", ["Negative", "Positive (Sickle Trait/Disease)"])],
        },
        {
            "code": "G6PD", "short_name": "G6PD", "name": "G6PD ENZYME QUANTITATIVE", "category": "Haematology", "price": 600.0, "sort_order": 57,
            "parameters": [_p("G6PD_VAL", "G6PD Activity", "U/g Hb", 4.6, 13.5, "4.6 - 13.5 U/g Hb", dec=2)],
        },
        {
            "code": "HB_ELEC", "short_name": "HBELEC", "name": "HAEMOGLOBIN ELECTROPHORESIS (HPLC)", "category": "Haematology", "price": 950.0, "sort_order": 58,
            "parameters": [
                _p("HBE_A", "Hb A (Adult)", "%", 96.0, 98.5, "96.0 - 98.5 %", dec=1),
                _p("HBE_A2", "Hb A2", "%", 1.5, 3.5, "1.5 - 3.5 %", dec=1),
                _p("HBE_F", "Hb F (Fetal)", "%", 0.0, 2.0, "0.0 - 2.0 %", dec=1),
                _p("HBE_S", "Hb S / Abnormal Variant", "%", 0.0, 0.0, "0.0 % (Absent)", dec=1),
            ],
        },
        {
            "code": "MALARIA_AG", "short_name": "MP-AG", "name": "MALARIA ANTIGEN RAPID TEST (Pv / Pf)", "category": "Haematology", "price": 300.0, "sort_order": 59,
            "parameters": [
                _qual("MAG_PV", "P. vivax Antigen", "Negative"),
                _qual("MAG_PF", "P. falciparum Antigen", "Negative"),
            ],
        },
        {
            "code": "ADE_LE", "short_name": "LECELL", "name": "L.E. CELL PHENOMENON (A.D.E.)", "category": "Haematology", "price": 300.0, "sort_order": 60,
            "parameters": [_qual("LE_RES", "L.E. Cell Phenomenon", "Negative", ["Negative", "Positive"])],
        },

        # ---- BIOCHEMISTRY, LIVER, RENAL, LIPID, CARDIAC & DIABETIC ----
        {
            "code": "GTT", "short_name": "GTT", "name": "ORAL GLUCOSE TOLERANCE TEST (GTT - 75g)", "category": "Biochemistry", "price": 350.0, "sort_order": 75,
            "parameters": [
                _p("GTT_F", "Fasting Blood Glucose", "mg/dl", 70, 100, "70 - 100 mg/dl", dec=0),
                _p("GTT_1H", "1 Hour Post Glucose", "mg/dl", 70, 180, "< 180 mg/dl", dec=0),
                _p("GTT_2H", "2 Hour Post Glucose", "mg/dl", 70, 140, "< 140 mg/dl", dec=0),
            ],
        },
        {
            "code": "HBA1C", "short_name": "HBA1C", "name": "GLYCOSYLATED HAEMOGLOBIN (HbA1c)", "category": "Biochemistry", "price": 500.0, "sort_order": 76,
            "parameters": [
                _p("HBA1C_PCT", "HbA1c (HPLC)", "%", 4.0, 5.6, "4.0 - 5.6 % (Prediabetes: 5.7-6.4, Diabetic: >=6.5)", dec=1),
                _p("EAG", "Estimated Average Glucose (eAG)", "mg/dl", 70, 126, "70 - 126 mg/dl", formula="(28.7 * {HBA1C_PCT}) - 46.7", dec=0),
            ],
        },
        {
            "code": "DIABETIC_PANEL", "short_name": "DIAB", "name": "DIABETIC PROFILE (FBS, PPBS, HbA1c, Urine Sugar)", "category": "Biochemistry", "price": 750.0, "sort_order": 77,
            "parameters": [
                _p("DP_FBS", "Fasting Blood Sugar", "mg/dl", 70, 110, "70 - 110 mg/dl", dec=0),
                _p("DP_PPBS", "Post Prandial Blood Sugar", "mg/dl", 70, 140, "70 - 140 mg/dl", dec=0),
                _p("DP_HBA1C", "HbA1c", "%", 4.0, 5.6, "4.0 - 5.6 %", dec=1),
                _qual("DP_USUG", "Urine Sugar", "Nil", ["Nil", "Trace", "+", "++", "+++"]),
            ],
        },
        {
            "code": "BILIRUBIN", "short_name": "BILI", "name": "SERUM BILIRUBIN (TOTAL, DIRECT, INDIRECT)", "category": "Biochemistry", "price": 200.0, "sort_order": 78,
            "parameters": [
                _p("B_TOT", "Bilirubin Total", "mg/dl", 0.2, 1.2, "0.2 - 1.2 mg/dl", dec=2),
                _p("B_DIR", "Bilirubin Direct (Conjugated)", "mg/dl", 0.0, 0.3, "0.0 - 0.3 mg/dl", dec=2),
                _p("B_IND", "Bilirubin Indirect (Unconjugated)", "mg/dl", 0.1, 0.9, "0.1 - 0.9 mg/dl", formula="{B_TOT} - {B_DIR}", dec=2),
            ],
        },
        {
            "code": "SGOT", "short_name": "SGOT", "name": "SERUM SGOT (AST)", "category": "Biochemistry", "price": 150.0, "sort_order": 79,
            "parameters": [_p("SGOT_VAL", "SGOT (AST)", "U/L", 5, 40, "5 - 40 U/L", dec=0)],
        },
        {
            "code": "SGPT", "short_name": "SGPT", "name": "SERUM SGPT (ALT)", "category": "Biochemistry", "price": 150.0, "sort_order": 80,
            "parameters": [_p("SGPT_VAL", "SGPT (ALT)", "U/L", 5, 40, "5 - 40 U/L", dec=0)],
        },
        {
            "code": "ALP", "short_name": "ALP", "name": "SERUM ALKALINE PHOSPHATASE (ALP)", "category": "Biochemistry", "price": 150.0, "sort_order": 81,
            "parameters": [_p("ALP_VAL", "Alkaline Phosphatase", "U/L", 40, 130, "40 - 130 U/L", dec=0)],
        },
        {
            "code": "TOTAL_PROTEIN", "short_name": "TP/ALB", "name": "SERUM TOTAL PROTEIN, ALBUMIN & A:G RATIO", "category": "Biochemistry", "price": 250.0, "sort_order": 82,
            "parameters": [
                _p("TP_VAL", "Total Protein", "g/dl", 6.4, 8.3, "6.4 - 8.3 g/dl", dec=2),
                _p("ALB_VAL", "Serum Albumin", "g/dl", 3.5, 5.2, "3.5 - 5.2 g/dl", dec=2),
                _p("GLB_VAL", "Serum Globulin", "g/dl", 2.0, 3.5, "2.0 - 3.5 g/dl", formula="{TP_VAL} - {ALB_VAL}", dec=2),
                _p("AG_RAT", "A:G Ratio", "", 1.1, 2.2, "1.1 - 2.2", formula="{ALB_VAL} / {GLB_VAL}", dec=2),
            ],
        },
        {
            "code": "UREA", "short_name": "UREA", "name": "BLOOD UREA", "category": "Biochemistry", "price": 120.0, "sort_order": 83,
            "parameters": [
                _p("UR_VAL", "Blood Urea", "mg/dl", 15, 40, "15 - 40 mg/dl", dec=1),
                _p("UR_BUN", "Blood Urea Nitrogen (BUN)", "mg/dl", 7, 20, "7 - 20 mg/dl", formula="{UR_VAL} / 2.14", dec=1),
            ],
        },
        {
            "code": "CREATININE", "short_name": "CREAT", "name": "SERUM CREATININE", "category": "Biochemistry", "price": 150.0, "sort_order": 84,
            "parameters": [_p("CR_VAL", "Serum Creatinine", "mg/dl", dec=2, ranges=[
                {"sex": "M", "low_value": 0.7, "high_value": 1.3, "display_text": "0.7 - 1.3 mg/dl"},
                {"sex": "F", "low_value": 0.5, "high_value": 1.1, "display_text": "0.5 - 1.1 mg/dl"},
                {"sex": "ALL", "low_value": 0.6, "high_value": 1.3, "display_text": "0.6 - 1.3 mg/dl"},
            ])],
        },
        {
            "code": "URIC_ACID", "short_name": "URIC", "name": "SERUM URIC ACID", "category": "Biochemistry", "price": 150.0, "sort_order": 85,
            "parameters": [_p("UA_VAL", "Serum Uric Acid", "mg/dl", dec=1, ranges=[
                {"sex": "M", "low_value": 3.5, "high_value": 7.2, "display_text": "3.5 - 7.2 mg/dl"},
                {"sex": "F", "low_value": 2.6, "high_value": 6.0, "display_text": "2.6 - 6.0 mg/dl"},
                {"sex": "ALL", "low_value": 3.0, "high_value": 7.0, "display_text": "3.0 - 7.0 mg/dl"},
            ])],
        },
        {
            "code": "CHOLESTEROL", "short_name": "CHOL", "name": "SERUM TOTAL CHOLESTEROL", "category": "Biochemistry", "price": 150.0, "sort_order": 86,
            "parameters": [_p("CHOL_VAL", "Total Cholesterol", "mg/dl", 120, 200, "Desirable < 200 mg/dl", dec=0)],
        },
        {
            "code": "TRIGLYCERIDE", "short_name": "TG", "name": "SERUM TRIGLYCERIDES", "category": "Biochemistry", "price": 200.0, "sort_order": 87,
            "parameters": [_p("TG_VAL", "Serum Triglycerides", "mg/dl", 50, 150, "Normal < 150 mg/dl", dec=0)],
        },
        {
            "code": "APOLIPOPROTEIN", "short_name": "APO", "name": "SERUM APOLIPOPROTEIN (A1 & B)", "category": "Biochemistry", "price": 900.0, "sort_order": 88,
            "parameters": [
                _p("APOA1", "Apolipoprotein A1", "mg/dl", 110, 205, "110 - 205 mg/dl", dec=0),
                _p("APOB", "Apolipoprotein B", "mg/dl", 55, 140, "55 - 140 mg/dl", dec=0),
                _p("APOB_A1", "Apo B / Apo A1 Ratio", "", 0.3, 0.9, "0.3 - 0.9", formula="{APOB} / {APOA1}", dec=2),
            ],
        },
        {
            "code": "ELECTROLYTES", "short_name": "ELEC", "name": "SERUM ELECTROLYTES (Na, K, Cl)", "category": "Biochemistry", "price": 350.0, "sort_order": 89,
            "parameters": [
                _p("NA", "Serum Sodium (Na+)", "mmol/L", 136, 145, "136 - 145 mmol/L", dec=1, mcode="NA"),
                _p("K", "Serum Potassium (K+)", "mmol/L", 3.5, 5.1, "3.5 - 5.1 mmol/L", dec=2, mcode="K"),
                _p("CL", "Serum Chloride (Cl-)", "mmol/L", 98, 107, "98 - 107 mmol/L", dec=1, mcode="CL"),
            ],
        },
        {
            "code": "CALCIUM", "short_name": "CA", "name": "SERUM CALCIUM", "category": "Biochemistry", "price": 200.0, "sort_order": 90,
            "parameters": [_p("CA_VAL", "Serum Calcium (Total)", "mg/dl", 8.6, 10.2, "8.6 - 10.2 mg/dl", dec=2)],
        },
        {
            "code": "ION_CALCIUM", "short_name": "ICA", "name": "IONISED CALCIUM", "category": "Biochemistry", "price": 450.0, "sort_order": 91,
            "parameters": [_p("ICA_VAL", "Ionised Calcium", "mmol/L", 1.12, 1.32, "1.12 - 1.32 mmol/L", dec=2)],
        },
        {
            "code": "PHOSPHORUS", "short_name": "PHOS", "name": "SERUM PHOSPHORUS", "category": "Biochemistry", "price": 200.0, "sort_order": 92,
            "parameters": [_p("PHOS_VAL", "Serum Inorganic Phosphorus", "mg/dl", 2.5, 4.5, "2.5 - 4.5 mg/dl", dec=2)],
        },
        {
            "code": "MAGNESIUM", "short_name": "MG", "name": "SERUM MAGNESIUM", "category": "Biochemistry", "price": 350.0, "sort_order": 93,
            "parameters": [_p("MG_VAL", "Serum Magnesium", "mg/dl", 1.7, 2.4, "1.7 - 2.4 mg/dl", dec=2)],
        },
        {
            "code": "BICARBONATE", "short_name": "HCO3", "name": "SERUM BICARBONATE (HCO3)", "category": "Biochemistry", "price": 350.0, "sort_order": 94,
            "parameters": [_p("HCO3_VAL", "Serum Bicarbonate", "mmol/L", 22, 29, "22 - 29 mmol/L", dec=1)],
        },
        {
            "code": "CARDIAC_PROFILE", "short_name": "CARDIAC", "name": "CARDIAC ENZYME PROFILE (CPK, CPK-MB, LDH, Trop-I)", "category": "Cardiac Markers", "price": 1500.0, "sort_order": 95,
            "parameters": [
                _p("CRD_CPK", "CPK Total", "U/L", 24, 195, "24 - 195 U/L", dec=0),
                _p("CRD_CKMB", "CPK - MB", "U/L", 0, 25, "0 - 25 U/L", dec=1),
                _p("CRD_LDH", "L.D.H. (Lactate Dehydrogenase)", "U/L", 135, 225, "135 - 225 U/L", dec=0),
                _qual("CRD_TROP", "Troponin I (Qualitative)", "Negative", ["Negative", "Positive"]),
            ],
        },
        {
            "code": "CPK_TOTAL", "short_name": "CPK", "name": "CPK TOTAL (CREATINE KINASE)", "category": "Cardiac Markers", "price": 400.0, "sort_order": 96,
            "parameters": [_p("CPK_VAL", "CPK Total", "U/L", 24, 195, "24 - 195 U/L", dec=0)],
        },
        {
            "code": "CPK_MB", "short_name": "CKMB", "name": "CPK - MB", "category": "Cardiac Markers", "price": 500.0, "sort_order": 97,
            "parameters": [_p("CKMB_VAL", "CPK - MB", "U/L", 0, 25, "0 - 25 U/L", dec=1)],
        },
        {
            "code": "TROPONIN_I", "short_name": "TROP-I", "name": "TROPONIN - I (CARDIAC)", "category": "Cardiac Markers", "price": 850.0, "sort_order": 98,
            "parameters": [
                _p("TROPI_NUM", "Troponin I (Quantitative)", "ng/ml", 0.0, 0.04, "< 0.04 ng/ml", dec=3),
                _qual("TROPI_QUAL", "Qualitative Interpretation", "Negative", ["Negative", "Positive"]),
            ],
        },
        {
            "code": "NT_PROBNP", "short_name": "NT-BNP", "name": "NT-proBNP", "category": "Cardiac Markers", "price": 1800.0, "sort_order": 99,
            "parameters": [_p("NTBNP_VAL", "NT-proBNP", "pg/ml", 0, 125, "< 125 pg/ml (Age <75)", dec=1)],
        },
        {
            "code": "LDH", "short_name": "LDH", "name": "SERUM L.D.H.", "category": "Biochemistry", "price": 350.0, "sort_order": 100,
            "parameters": [_p("LDH_VAL", "Lactate Dehydrogenase (LDH)", "U/L", 135, 225, "135 - 225 U/L", dec=0)],
        },
        {
            "code": "AMYLASE", "short_name": "AMY", "name": "SERUM AMYLASE", "category": "Biochemistry", "price": 350.0, "sort_order": 101,
            "parameters": [_p("AMY_VAL", "Serum Amylase", "U/L", 28, 100, "28 - 100 U/L", dec=0)],
        },
        {
            "code": "LIPASE", "short_name": "LIPASE", "name": "SERUM LIPASE", "category": "Biochemistry", "price": 450.0, "sort_order": 102,
            "parameters": [_p("LIP_VAL", "Serum Lipase", "U/L", 13, 60, "13 - 60 U/L", dec=0)],
        },
        {
            "code": "IRON_PROFILE", "short_name": "IRON-P", "name": "IRON DEFICIENCY PROFILE (IRON, TIBC, FERRITIN)", "category": "Biochemistry", "price": 1100.0, "sort_order": 103,
            "parameters": [
                _p("IR_FE", "Serum Iron", "µg/dl", 60, 170, "60 - 170 µg/dl", dec=1),
                _p("IR_TIBC", "Total Iron Binding Capacity (TIBC)", "µg/dl", 250, 450, "250 - 450 µg/dl", dec=1),
                _p("IR_SAT", "Transferrin Saturation", "%", 15, 50, "15 - 50 %", formula="({IR_FE} * 100) / {IR_TIBC}", dec=1),
                _p("IR_FERR", "Serum Ferritin", "ng/ml", 20, 250, "M: 30-300 | F: 15-200 ng/ml", dec=1),
            ],
        },
        {
            "code": "SERUM_IRON", "short_name": "IRON", "name": "SERUM IRON", "category": "Biochemistry", "price": 350.0, "sort_order": 104,
            "parameters": [_p("FE_ONLY", "Serum Iron", "µg/dl", 60, 170, "60 - 170 µg/dl", dec=1)],
        },
        {
            "code": "FERRITIN", "short_name": "FERR", "name": "SERUM FERRITIN", "category": "Biochemistry", "price": 650.0, "sort_order": 105,
            "parameters": [_p("FERR_VAL", "Serum Ferritin", "ng/ml", dec=1, ranges=[
                {"sex": "M", "low_value": 30, "high_value": 300, "display_text": "30 - 300 ng/ml"},
                {"sex": "F", "low_value": 15, "high_value": 200, "display_text": "15 - 200 ng/ml"},
                {"sex": "ALL", "low_value": 20, "high_value": 250, "display_text": "20 - 250 ng/ml"},
            ])],
        },
        {
            "code": "AMMONIA", "short_name": "NH3", "name": "PLASMA AMMONIA", "category": "Biochemistry", "price": 750.0, "sort_order": 106,
            "parameters": [_p("NH3_VAL", "Plasma Ammonia", "µmol/L", 11, 51, "11 - 51 µmol/L", dec=1)],
        },
        {
            "code": "ACID_PHOS", "short_name": "ACP", "name": "SERUM ACID PHOSPHATASE (TOTAL)", "category": "Biochemistry", "price": 350.0, "sort_order": 107,
            "parameters": [_p("ACP_VAL", "Acid Phosphatase Total", "U/L", 0, 6.5, "Up to 6.5 U/L", dec=2)],
        },
        {
            "code": "CHOLINESTERASE", "short_name": "CHE", "name": "SERUM CHOLINESTERASE (PSEUDOCHOLINESTERASE)", "category": "Biochemistry", "price": 450.0, "sort_order": 108,
            "parameters": [_p("CHE_VAL", "Serum Cholinesterase", "U/L", 5300, 12900, "5300 - 12900 U/L", dec=0)],
        },
        {
            "code": "CERULOPLASMIN", "short_name": "CERU", "name": "SERUM CERULOPLASMIN", "category": "Biochemistry", "price": 900.0, "sort_order": 109,
            "parameters": [_p("CERU_VAL", "Serum Ceruloplasmin", "mg/dl", 20, 60, "20 - 60 mg/dl", dec=1)],
        },
        {
            "code": "ADA", "short_name": "ADA", "name": "ADENOSINE DEAMINASE (ADA)", "category": "Biochemistry", "price": 650.0, "sort_order": 110,
            "parameters": [_p("ADA_VAL", "Adenosine Deaminase (ADA)", "U/L", 0, 40, "Normal: < 30 U/L | Suspicious: 30-40 | Positive: > 40 U/L", dec=1)],
        },
        {
            "code": "IL6", "short_name": "IL-6", "name": "INTERLEUKIN - 6 (IL-6)", "category": "Biochemistry", "price": 1500.0, "sort_order": 111,
            "parameters": [_p("IL6_VAL", "Interleukin-6 (IL-6)", "pg/ml", 0, 7.0, "< 7.0 pg/ml", dec=2)],
        },
        {
            "code": "PROCALCITONIN", "short_name": "PCT", "name": "SERUM PROCALCITONIN (PCT)", "category": "Biochemistry", "price": 1800.0, "sort_order": 112,
            "parameters": [_p("PCT_VAL", "Procalcitonin (PCT)", "ng/ml", 0.0, 0.5, "< 0.5 ng/ml (Sepsis risk > 2.0)", dec=2)],
        },
        {
            "code": "COMPLEMENT_C3_C4", "short_name": "C3/C4", "name": "COMPLEMENT ESTIMATION (C3 & C4)", "category": "Immunology", "price": 1100.0, "sort_order": 113,
            "parameters": [
                _p("C3_VAL", "Complement C3 Level", "mg/dl", 90, 180, "90 - 180 mg/dl", dec=1),
                _p("C4_VAL", "Complement C4 Level", "mg/dl", 10, 40, "10 - 40 mg/dl", dec=1),
            ],
        },
        {
            "code": "ACE", "short_name": "ACE", "name": "SERUM ACE (ANGIOTENSIN CONVERTING ENZYME)", "category": "Biochemistry", "price": 1100.0, "sort_order": 114,
            "parameters": [_p("ACE_VAL", "Serum ACE Level", "U/L", 8, 52, "8 - 52 U/L", dec=1)],
        },
        {
            "code": "MICROALBUMIN", "short_name": "MALB", "name": "URINE MICROALBUMIN & ACR", "category": "Renal / Urine", "price": 550.0, "sort_order": 115,
            "parameters": [
                _p("MALB_VAL", "Urine Microalbumin", "mg/L", 0, 20, "< 20 mg/L", dec=1),
                _p("MALB_CR", "Spot Urine Creatinine", "mg/dl", 20, 320, "20 - 320 mg/dl", dec=1),
                _p("MALB_ACR", "Albumin / Creatinine Ratio (ACR)", "mg/g", 0, 30, "< 30 mg/g", formula="({MALB_VAL} * 100) / {MALB_CR}", dec=1),
            ],
        },
        {
            "code": "URINE_24HR_PROT", "short_name": "24UP", "name": "24 HOURS URINARY PROTEIN", "category": "Renal / Urine", "price": 350.0, "sort_order": 116,
            "parameters": [
                _p("U24_VOL", "24 Hr Urine Volume", "ml", 800, 2000, "800 - 2000 ml", dec=0),
                _p("U24_PROT", "24 Hr Urinary Protein", "mg/24hr", 0, 150, "< 150 mg/24hr", dec=1),
                _p("U24_CREAT", "24 Hr Urine Creatinine", "mg/24hr", 600, 1800, "600 - 1800 mg/24hr", dec=0),
            ],
        },
        {
            "code": "URINE_CHEM", "short_name": "UCHEM", "name": "URINARY ELECTROLYTES & CHEMISTRY", "category": "Renal / Urine", "price": 600.0, "sort_order": 117,
            "parameters": [
                _p("UC_NA", "Urinary Sodium", "mmol/L", 40, 220, "40 - 220 mmol/L", dec=1),
                _p("UC_K", "Urinary Potassium", "mmol/L", 25, 125, "25 - 125 mmol/L", dec=1),
                _p("UC_CA", "Urinary Calcium", "mg/dl", 5, 25, "5 - 25 mg/dl", dec=1),
                _p("UC_UREA", "Urinary Urea", "g/24hr", 20, 35, "20 - 35 g/24hr", dec=1),
                _p("UC_UA", "Urinary Uric Acid", "mg/24hr", 250, 750, "250 - 750 mg/24hr", dec=0),
            ],
        },

        # ---- ENDOCRINOLOGY / HORMONES & FERTILITY ----
        {
            "code": "TFT", "short_name": "TFT", "name": "THYROID FUNCTION TEST (T3, T4, TSH)", "category": "Endocrinology", "price": 500.0, "sort_order": 120,
            "parameters": [
                _p("T3_TOT", "Total Triiodothyronine (T3)", "ng/ml", 0.60, 1.81, "0.60 - 1.81 ng/ml", dec=2),
                _p("T4_TOT", "Total Thyroxine (T4)", "µg/dl", 4.5, 12.6, "4.5 - 12.6 µg/dl", dec=2),
                _p("TSH_VAL", "Thyroid Stimulating Hormone (TSH)", "µIU/ml", 0.35, 5.50, "0.35 - 5.50 µIU/ml", dec=2),
            ],
        },
        {
            "code": "FTFT", "short_name": "FT3/4/TSH", "name": "FREE THYROID PROFILE (FT3, FT4, TSH)", "category": "Endocrinology", "price": 750.0, "sort_order": 121,
            "parameters": [
                _p("FT3_VAL", "Free T3 (FT3)", "pg/ml", 2.3, 4.2, "2.3 - 4.2 pg/ml", dec=2),
                _p("FT4_VAL", "Free T4 (FT4)", "ng/dl", 0.89, 1.76, "0.89 - 1.76 ng/dl", dec=2),
                _p("FTSH_VAL", "TSH (Ultrasensitive)", "µIU/ml", 0.35, 5.50, "0.35 - 5.50 µIU/ml", dec=2),
            ],
        },
        {
            "code": "TSH_ONLY", "short_name": "TSH", "name": "SERUM TSH", "category": "Endocrinology", "price": 250.0, "sort_order": 122,
            "parameters": [_p("TSH_SINGLE", "TSH (Thyroid Stimulating Hormone)", "µIU/ml", 0.35, 5.50, "0.35 - 5.50 µIU/ml", dec=2)],
        },
        {
            "code": "ANTI_TPO", "short_name": "TPO", "name": "ANTI-TPO ANTIBODY (THYROID PEROXIDASE)", "category": "Endocrinology", "price": 950.0, "sort_order": 123,
            "parameters": [_p("ATPO_VAL", "Anti-TPO Antibody", "IU/ml", 0, 34, "< 34 IU/ml", dec=1)],
        },
        {
            "code": "FSH_LH_PRL", "short_name": "FSH/LH/PRL", "name": "FERTILITY HORMONE PROFILE (FSH, LH, PROLACTIN)", "category": "Endocrinology", "price": 1100.0, "sort_order": 124,
            "parameters": [
                _p("FSH_V", "FSH (Follicle Stimulating Hormone)", "mIU/ml", 1.5, 12.5, "Follicular: 3.5-12.5 | Male: 1.5-12.4", dec=2),
                _p("LH_V", "LH (Luteinizing Hormone)", "mIU/ml", 1.7, 12.6, "Follicular: 2.4-12.6 | Male: 1.7-8.6", dec=2),
                _p("PRL_V", "Serum Prolactin", "ng/ml", 4.0, 23.3, "Female: 4.8-23.3 | Male: 4.0-15.2 ng/ml", dec=2),
            ],
        },
        {
            "code": "BETA_HCG", "short_name": "BHCG", "name": "SERUM BETA - HCG (QUANTITATIVE)", "category": "Endocrinology", "price": 650.0, "sort_order": 125,
            "parameters": [_p("BHCG_VAL", "Beta-hCG", "mIU/ml", 0, 5.0, "Non-Pregnant: < 5.0 mIU/ml", dec=2)],
        },
        {
            "code": "PROGESTERONE", "short_name": "PROG", "name": "SERUM PROGESTERONE", "category": "Endocrinology", "price": 600.0, "sort_order": 126,
            "parameters": [_p("PROG_VAL", "Progesterone", "ng/ml", 0.2, 25.0, "Follicular: <1.5 | Luteal: 2-25 ng/ml", dec=2)],
        },
        {
            "code": "TESTOSTERONE", "short_name": "TEST", "name": "SERUM TOTAL TESTOSTERONE", "category": "Endocrinology", "price": 650.0, "sort_order": 127,
            "parameters": [_p("TESTO_VAL", "Total Testosterone", "ng/dl", dec=1, ranges=[
                {"sex": "M", "low_value": 249, "high_value": 836, "display_text": "249 - 836 ng/dl"},
                {"sex": "F", "low_value": 8, "high_value": 48, "display_text": "8 - 48 ng/dl"},
                {"sex": "ALL", "low_value": 200, "high_value": 800, "display_text": "M: 249-836 | F: 8-48 ng/dl"},
            ])],
        },
        {
            "code": "AMH", "short_name": "AMH", "name": "ANTI-MULLERIAN HORMONE (AMH)", "category": "Endocrinology", "price": 1800.0, "sort_order": 128,
            "parameters": [_p("AMH_VAL", "AMH", "ng/ml", 1.0, 4.0, "Optimal Fertility: 1.0 - 4.0 ng/ml", dec=2)],
        },
        {
            "code": "PTH", "short_name": "PTH", "name": "INTACT PARATHYROID HORMONE (PTH)", "category": "Endocrinology", "price": 1200.0, "sort_order": 129,
            "parameters": [_p("PTH_VAL", "Intact PTH", "pg/ml", 15, 65, "15 - 65 pg/ml", dec=1)],
        },
        {
            "code": "INSULIN_HOMA", "short_name": "INS/HOMA", "name": "SERUM INSULIN (FASTING) & HOMA-IR", "category": "Endocrinology", "price": 900.0, "sort_order": 130,
            "parameters": [
                _p("INS_F", "Fasting Serum Insulin", "µIU/ml", 2.6, 24.9, "2.6 - 24.9 µIU/ml", dec=2),
                _p("INS_GLU", "Fasting Blood Glucose", "mg/dl", 70, 100, "70 - 100 mg/dl", dec=0),
                _p("HOMA_IR", "HOMA-IR Index", "", 0.0, 2.5, "< 2.0 Normal | > 2.5 Insulin Resistance", formula="({INS_F} * {INS_GLU}) / 405", dec=2),
            ],
        },
        {
            "code": "CPEPTIDE", "short_name": "C-PEP", "name": "SERUM C - PEPTIDE", "category": "Endocrinology", "price": 950.0, "sort_order": 131,
            "parameters": [_p("CPEP_VAL", "C-Peptide (Fasting)", "ng/ml", 0.9, 4.3, "0.9 - 4.3 ng/ml", dec=2)],
        },
        {
            "code": "CORTISOL", "short_name": "CORT", "name": "SERUM CORTISOL (MORNING)", "category": "Endocrinology", "price": 650.0, "sort_order": 132,
            "parameters": [_p("CORT_VAL", "Serum Cortisol (8 AM)", "µg/dl", 6.2, 19.4, "Morning: 6.2 - 19.4 µg/dl", dec=2)],
        },

        # ---- SEROLOGY, INFECTIOUS DISEASE, IMMUNOLOGY & ALLERGY ----
        {
            "code": "WIDAL_TUBE", "short_name": "WIDAL-T", "name": "WIDAL TEST (TUBE METHOD)", "category": "Serology", "price": 300.0,
            "has_specimen_line": 1, "default_specimen": "Serum", "default_method": "TUBE AGGLUTINATION", "show_unit_column": 0, "sort_order": 140,
            "parameters": [
                _p("WT_TO", "S. Typhi 'O'", itype="select", opts=["< 1:20", "1:40", "1:80", "1:160", "1:320"], defv="< 1:20", ranges=[{"sex": "ALL", "display_text": "< 1:80", "abnormal_when_not_equal": "< 1:20"}]),
                _p("WT_TH", "S. Typhi 'H'", itype="select", opts=["< 1:20", "1:40", "1:80", "1:160", "1:320"], defv="< 1:20", ranges=[{"sex": "ALL", "display_text": "< 1:80", "abnormal_when_not_equal": "< 1:20"}]),
                _p("WT_AH", "S. Paratyphi 'AH'", itype="select", opts=["< 1:20", "1:40", "1:80", "1:160", "1:320"], defv="< 1:20", ranges=[{"sex": "ALL", "display_text": "< 1:80", "abnormal_when_not_equal": "< 1:20"}]),
                _p("WT_BH", "S. Paratyphi 'BH'", itype="select", opts=["< 1:20", "1:40", "1:80", "1:160", "1:320"], defv="< 1:20", ranges=[{"sex": "ALL", "display_text": "< 1:80", "abnormal_when_not_equal": "< 1:20"}]),
            ],
        },
        {
            "code": "TYPHIDOT", "short_name": "TYPHI", "name": "TYPHIDOT (IgM & IgG)", "category": "Serology", "price": 350.0, "sort_order": 141,
            "parameters": [
                _qual("TD_IGM", "Salmonella Typhi IgM", "Non-Reactive", ["Non-Reactive", "Reactive"]),
                _qual("TD_IGG", "Salmonella Typhi IgG", "Non-Reactive", ["Non-Reactive", "Reactive"]),
            ],
        },
        {
            "code": "DENGUE_DUO", "short_name": "DENGUE", "name": "DENGUE PROFILE (NS1 Ag, IgM, IgG)", "category": "Serology", "price": 900.0, "sort_order": 142,
            "parameters": [
                _qual("DENG_NS1", "Dengue NS1 Antigen", "Negative"),
                _qual("DENG_IGM", "Dengue IgM Antibody", "Negative"),
                _qual("DENG_IGG", "Dengue IgG Antibody", "Negative"),
            ],
        },
        {
            "code": "DENGUE_ELISA", "short_name": "DENG-EL", "name": "DENGUE BY ELISA (NS1 / IgM)", "category": "Serology", "price": 1200.0, "sort_order": 143,
            "parameters": [
                _p("DEL_VAL", "Dengue IgM ELISA (Index)", "Index", 0.0, 0.9, "< 0.9 Negative | > 1.1 Positive", dec=2),
                _qual("DEL_INT", "ELISA Interpretation", "Negative", ["Negative", "Equivocal", "Positive"]),
            ],
        },
        {
            "code": "CHIKUNGUNYA", "short_name": "CHIKUN", "name": "CHIKUNGUNYA IgM & IgG", "category": "Serology", "price": 600.0, "sort_order": 144,
            "parameters": [
                _qual("CHIK_IGM", "Chikungunya IgM", "Non-Reactive", ["Non-Reactive", "Reactive"]),
                _qual("CHIK_IGG", "Chikungunya IgG", "Non-Reactive", ["Non-Reactive", "Reactive"]),
            ],
        },
        {
            "code": "HIV", "short_name": "HIV", "name": "HIV I & II ANTIBODY (TRIDOT)", "category": "Serology", "price": 350.0, "sort_order": 145,
            "parameters": [_qual("HIV_RES", "HIV I & II Antibody Screening", "Non-Reactive", ["Non-Reactive", "Reactive"])],
        },
        {
            "code": "HBSAG", "short_name": "HBSAG", "name": "HBsAg (AUSTRALIA ANTIGEN)", "category": "Serology", "price": 300.0, "sort_order": 146,
            "parameters": [_qual("HBSAG_RES", "Hepatitis B Surface Antigen (HBsAg)", "Non-Reactive", ["Non-Reactive", "Reactive"])],
        },
        {
            "code": "HCV", "short_name": "HCV", "name": "ANTI-HCV ANTIBODY", "category": "Serology", "price": 450.0, "sort_order": 147,
            "parameters": [_qual("HCV_RES", "Hepatitis C Virus (Anti-HCV)", "Non-Reactive", ["Non-Reactive", "Reactive"])],
        },
        {
            "code": "HEPATITIS_MARKER", "short_name": "HEP-P", "name": "HEPATITIS VIRAL MARKER PROFILE", "category": "Serology", "price": 1600.0, "sort_order": 148,
            "parameters": [
                _qual("HM_HBSAG", "HBsAg (Hepatitis B)", "Non-Reactive", ["Non-Reactive", "Reactive"]),
                _qual("HM_HCV", "Anti-HCV (Hepatitis C)", "Non-Reactive", ["Non-Reactive", "Reactive"]),
                _qual("HM_HAV", "Anti-HAV IgM (Hepatitis A)", "Non-Reactive", ["Non-Reactive", "Reactive"]),
                _qual("HM_HEV", "Anti-HEV IgM (Hepatitis E)", "Non-Reactive", ["Non-Reactive", "Reactive"]),
            ],
        },
        {
            "code": "VDRL", "short_name": "VDRL", "name": "V.D.R.L. TEST (RPR)", "category": "Serology", "price": 200.0, "sort_order": 149,
            "parameters": [_qual("VDRL_RES", "VDRL / RPR Slide Flocculation", "Non-Reactive", ["Non-Reactive", "Reactive (1:2)", "Reactive (1:4)", "Reactive (1:8+)"])],
        },
        {
            "code": "CRP", "short_name": "CRP", "name": "C - REACTIVE PROTEIN (CRP - QUANTITATIVE)", "category": "Serology", "price": 350.0, "sort_order": 150,
            "parameters": [_p("CRP_VAL", "C-Reactive Protein (CRP)", "mg/L", 0.0, 6.0, "< 6.0 mg/L", dec=2)],
        },
        {
            "code": "ASO", "short_name": "ASO", "name": "ASO TITRE (ANTI-STREPTOLYSIN O)", "category": "Serology", "price": 350.0, "sort_order": 151,
            "parameters": [_p("ASO_VAL", "ASO Titre", "IU/ml", 0, 200, "< 200 IU/ml", dec=0)],
        },
        {
            "code": "RA_FACTOR", "short_name": "RA", "name": "RHEUMATOID ARTHRITIS (RA) FACTOR QUANTITATIVE", "category": "Immunology", "price": 450.0, "sort_order": 152,
            "parameters": [_p("RA_VAL", "RA Factor (Quantitative)", "IU/ml", 0, 14, "< 14 IU/ml", dec=1)],
        },
        {
            "code": "ANTI_CCP", "short_name": "ACCP", "name": "ANTI - CCP ANTIBODY", "category": "Immunology", "price": 1300.0, "sort_order": 153,
            "parameters": [_p("ACCP_VAL", "Anti-CCP Antibody", "U/ml", 0, 17, "< 17 U/ml Negative", dec=1)],
        },
        {
            "code": "ANA", "short_name": "ANA", "name": "ANTINUCLEAR ANTIBODY (ANA)", "category": "Immunology", "price": 1200.0, "sort_order": 154,
            "parameters": [
                _p("ANA_VAL", "ANA Titre / Index", "Index", 0, 1.0, "< 1.0 Negative", dec=2),
                _qual("ANA_PAT", "ANA Pattern / Result", "Negative", ["Negative", "Homogeneous Positive", "Speckled Positive", "Nucleolar Positive"]),
            ],
        },
        {
            "code": "ANTI_AMA", "short_name": "AMA", "name": "ANTI - MITOCHONDRIAL ANTIBODY (AMA)", "category": "Immunology", "price": 1400.0, "sort_order": 155,
            "parameters": [_qual("AMA_RES", "Anti-Mitochondrial Antibody (AMA)", "Negative")],
        },
        {
            "code": "ANTI_DSG", "short_name": "DSG", "name": "ANTI - DESMOGLEIN (DSG 1 & 3)", "category": "Immunology", "price": 2200.0, "sort_order": 156,
            "parameters": [
                _p("DSG1", "Anti-Desmoglein 1", "U/ml", 0, 20, "< 20 U/ml", dec=1),
                _p("DSG3", "Anti-Desmoglein 3", "U/ml", 0, 20, "< 20 U/ml", dec=1),
            ],
        },
        {
            "code": "TORCH_10", "short_name": "TORCH10", "name": "TORCH 10 PARAMETER PROFILE (IgG & IgM)", "category": "Serology", "price": 2400.0, "page_break_before": 1, "sort_order": 157,
            "parameters": [
                _qual("TOXO_G", "Toxoplasma IgG", "Negative"),
                _qual("TOXO_M", "Toxoplasma IgM", "Negative"),
                _qual("RUB_G", "Rubella IgG", "Negative"),
                _qual("RUB_M", "Rubella IgM", "Negative"),
                _qual("CMV_G", "Cytomegalovirus (CMV) IgG", "Negative"),
                _qual("CMV_M", "Cytomegalovirus (CMV) IgM", "Negative"),
                _qual("HSV1_G", "Herpes Simplex Virus 1 IgG", "Negative"),
                _qual("HSV1_M", "Herpes Simplex Virus 1 IgM", "Negative"),
                _qual("HSV2_G", "Herpes Simplex Virus 2 IgG", "Negative"),
                _qual("HSV2_M", "Herpes Simplex Virus 2 IgM", "Negative"),
            ],
        },
        {
            "code": "RUBELLA", "short_name": "RUBELLA", "name": "RUBELLA IgG & IgM", "category": "Serology", "price": 900.0, "sort_order": 158,
            "parameters": [
                _p("RUB_IGG_V", "Rubella IgG", "IU/ml", 0, 10, "< 10 IU/ml Non-Immune | >= 10 Immune", dec=1),
                _qual("RUB_IGM_V", "Rubella IgM", "Negative"),
            ],
        },
        {
            "code": "COVID_RTPCR", "short_name": "COVID-PCR", "name": "COVID-19 RT-PCR / RAPID ANTIGEN", "category": "Molecular", "price": 700.0, "sort_order": 159,
            "parameters": [
                _qual("COV_AG", "SARS-CoV-2 Rapid Antigen", "Negative"),
                _qual("COV_PCR", "SARS-CoV-2 RT-PCR", "Negative"),
            ],
        },
        {
            "code": "TB_GOLD", "short_name": "TBGOLD", "name": "QUANTIFERON - TB GOLD (IGRA)", "category": "Immunology", "price": 2400.0, "sort_order": 160,
            "parameters": [_qual("TBG_RES", "QuantiFERON-TB Gold (Interferon Gamma)", "Negative", ["Negative", "Indeterminate", "Positive"])],
        },
        {
            "code": "HLA_B27", "short_name": "HLAB27", "name": "HLA - B27 (FLOW CYTOMETRY / PCR)", "category": "Immunology", "price": 2200.0, "sort_order": 161,
            "parameters": [_qual("HLAB27_R", "HLA-B27 Antigen", "Negative", ["Negative", "Positive"])],
        },
        {
            "code": "DNA_QUANT", "short_name": "HBV-DNA", "name": "VIRAL DNA / RNA QUANTITATIVE (PCR)", "category": "Molecular", "price": 4500.0, "sort_order": 162,
            "parameters": [_p("DNA_IU", "Viral Load (Quantitative)", "IU/ml", 0, 20, "Target Not Detected (< 20 IU/ml)", dec=0)],
        },
        {
            "code": "ALLERGY_PANEL", "short_name": "ALLERGY", "name": "COMPREHENSIVE ALLERGY PROFILE & TOTAL IgE", "category": "Immunology", "price": 3200.0, "sort_order": 163,
            "parameters": [
                _p("AL_IGE", "Total Serum IgE", "IU/ml", 0, 100, "< 100 IU/ml", dec=1),
                _qual("AL_VEG", "Vegetarian Food Panel", "Negative", ["Negative", "Mildly Positive", "Moderately Positive", "Strongly Positive"]),
                _qual("AL_NONVEG", "Non-Veg Food Panel", "Negative", ["Negative", "Mildly Positive", "Strongly Positive"]),
                _qual("AL_INH", "Inhalant / Dust / Pollen Panel", "Negative", ["Negative", "Mildly Positive", "Strongly Positive"]),
                _qual("AL_DRUG", "Drug Sensitivity Screen", "Negative", ["Negative", "Positive"]),
            ],
        },

        # ---- TUMOR MARKERS & VITAMINS ----
        {
            "code": "VIT_D", "short_name": "VITD", "name": "25-HYDROXY VITAMIN D (VIT D3)", "category": "Vitamins", "price": 1200.0, "sort_order": 170,
            "parameters": [_p("VITD_V", "25-OH Vitamin D (Total)", "ng/ml", 30, 100, "Deficient <20 | Insufficient 20-29 | Sufficient 30-100 ng/ml", dec=1)],
        },
        {
            "code": "VIT_B12", "short_name": "B12", "name": "SERUM VITAMIN B12", "category": "Vitamins", "price": 900.0, "sort_order": 171,
            "parameters": [_p("B12_V", "Vitamin B12", "pg/ml", 211, 911, "211 - 911 pg/ml", dec=0)],
        },
        {
            "code": "PSA", "short_name": "PSA", "name": "PROSTATE SPECIFIC ANTIGEN (TOTAL PSA)", "category": "Tumor Markers", "price": 750.0, "sort_order": 172,
            "parameters": [_p("PSA_V", "Total PSA", "ng/ml", 0.0, 4.0, "< 4.0 ng/ml", dec=2)],
        },
        {
            "code": "CA_125", "short_name": "CA125", "name": "CA - 125 (OVARIAN MARKER)", "category": "Tumor Markers", "price": 1100.0, "sort_order": 173,
            "parameters": [_p("CA125_V", "CA-125", "U/ml", 0.0, 35.0, "< 35.0 U/ml", dec=1)],
        },
        {
            "code": "CA_15_3", "short_name": "CA15.3", "name": "CA 15.3 (BREAST MARKER)", "category": "Tumor Markers", "price": 1200.0, "sort_order": 174,
            "parameters": [_p("CA153_V", "CA 15.3", "U/ml", 0.0, 30.0, "< 30.0 U/ml", dec=1)],
        },
        {
            "code": "CA_19_9", "short_name": "CA19.9", "name": "CA 19.9 (PANCREATIC / GI MARKER)", "category": "Tumor Markers", "price": 1200.0, "sort_order": 175,
            "parameters": [_p("CA199_V", "CA 19.9", "U/ml", 0.0, 37.0, "< 37.0 U/ml", dec=1)],
        },
        {
            "code": "CEA", "short_name": "CEA", "name": "CARCINOEMBRYONIC ANTIGEN (CEA)", "category": "Tumor Markers", "price": 850.0, "sort_order": 176,
            "parameters": [_p("CEA_V", "CEA", "ng/ml", 0.0, 3.8, "Non-Smoker: < 3.8 | Smoker: < 5.5 ng/ml", dec=2)],
        },
        {
            "code": "AFP", "short_name": "AFP", "name": "ALPHA - FETOPROTEIN (AFP)", "category": "Tumor Markers", "price": 850.0, "sort_order": 177,
            "parameters": [_p("AFP_V", "Alpha Fetoprotein (AFP)", "ng/ml", 0.0, 8.5, "< 8.5 ng/ml (Non-Pregnant)", dec=2)],
        },
        {
            "code": "CHROMOGRANIN_A", "short_name": "CGA", "name": "CHROMOGRANIN - A", "category": "Tumor Markers", "price": 3200.0, "sort_order": 178,
            "parameters": [_p("CGA_V", "Chromogranin-A", "ng/ml", 0, 100, "< 100 ng/ml", dec=1)],
        },
        {
            "code": "BIO_CTX", "short_name": "CTX", "name": "SERUM BETA - CROSS LAPS (CTX)", "category": "Bone Markers", "price": 1800.0, "sort_order": 179,
            "parameters": [_p("CTX_V", "Beta-CTX", "pg/ml", 100, 700, "100 - 700 pg/ml", dec=0)],
        },

        # ---- CLINICAL PATHOLOGY (URINE, STOOL, SEMEN, FLUIDS, SPUTUM) ----
        {
            "code": "URINE_RM", "short_name": "URINE", "name": "URINE ROUTINE & MICROSCOPIC EXAMINATION", "category": "Clinical Pathology", "price": 120.0, "page_break_before": 1, "sort_order": 185,
            "parameters": [
                _p("UR_COL", "Colour", itype="select", opts=["Pale Yellow", "Yellow", "Dark Yellow", "Reddish"], defv="Pale Yellow", grp="PHYSICAL EXAMINATION", show_nr=0),
                _p("UR_APP", "Appearance", itype="select", opts=["Clear", "Slightly Turbid", "Turbid"], defv="Clear", grp="PHYSICAL EXAMINATION", show_nr=0),
                _p("UR_PH", "Reaction (pH)", "", 4.5, 8.0, "4.5 - 8.0", defv="6.0", dec=1, grp="PHYSICAL EXAMINATION"),
                _p("UR_SPG", "Specific Gravity", "", 1.005, 1.030, "1.005 - 1.030", defv="1.015", dec=3, grp="PHYSICAL EXAMINATION"),
                _qual("UR_ALB", "Urine Albumin (Protein)", "Nil", ["Nil", "Trace", "+", "++", "+++"], grp="CHEMICAL EXAMINATION"),
                _qual("UR_SUG", "Urine Sugar (Glucose)", "Nil", ["Nil", "Trace", "+", "++", "+++"], grp="CHEMICAL EXAMINATION"),
                _qual("UR_KET", "Ketone Bodies (Acetone)", "Negative", ["Negative", "Positive (+)"], grp="CHEMICAL EXAMINATION"),
                _qual("UR_BS", "Bile Salts & Bile Pigments", "Negative", ["Negative", "Positive"], grp="CHEMICAL EXAMINATION"),
                _p("UR_PUS", "Pus Cells (WBC)", "/hpf", 0, 5, "0 - 5 /hpf", defv="1-2", itype="text", grp="MICROSCOPIC EXAMINATION"),
                _p("UR_RBC", "Red Blood Cells (RBC)", "/hpf", 0, 2, "0 - 2 /hpf", defv="Nil", itype="text", grp="MICROSCOPIC EXAMINATION"),
                _p("UR_EPI", "Epithelial Cells", "/hpf", 0, 5, "0 - 5 /hpf", defv="1-2", itype="text", grp="MICROSCOPIC EXAMINATION"),
                _p("UR_CAST", "Casts & Crystals", "", defv="Absent", itype="text", grp="MICROSCOPIC EXAMINATION", show_nr=0),
            ],
        },
        {
            "code": "UPT", "short_name": "UPT", "name": "URINE PREGNANCY TEST (UPT)", "category": "Clinical Pathology", "price": 150.0, "sort_order": 186,
            "parameters": [_qual("UPT_RES", "Urine hCG Pregnancy Card Test", "Negative", ["Negative", "Positive", "Faint Positive"])],
        },
        {
            "code": "STOOL_RM", "short_name": "STOOL", "name": "STOOL ROUTINE & MICROSCOPY", "category": "Clinical Pathology", "price": 150.0, "sort_order": 187,
            "parameters": [
                _p("ST_COL", "Colour & Consistency", "", defv="Yellowish / Semi-solid", itype="text", show_nr=0),
                _qual("ST_OB", "Occult Blood", "Negative"),
                _qual("ST_RS", "Reducing Substance", "Negative"),
                _qual("ST_OVA", "Ova & Cysts", "Not Seen", ["Not Seen", "Entamoeba histolytica Seen", "Giardia lamblia Seen", "Ascaris Ova Seen"]),
                _qual("ST_ROT", "Rotavirus Antigen", "Negative"),
                _p("ST_PUS", "Pus Cells", "/hpf", defv="1-2", itype="text", show_nr=0),
                _qual("ST_HD", "Hanging Drop (Vibrio cholerae motility)", "Negative", ["Negative", "Positive (Darting Motility)"]),
            ],
        },
        {
            "code": "SEMEN", "short_name": "SEMEN", "name": "SEMEN ANALYSIS", "category": "Clinical Pathology", "price": 350.0, "page_break_before": 1, "sort_order": 188,
            "parameters": [
                _p("SEM_VOL", "Volume", "ml", 1.5, 6.0, ">= 1.5 ml", dec=1),
                _p("SEM_LIQ", "Liquefaction Time", "min", 15, 60, "Within 60 min", defv="30", dec=0),
                _p("SEM_PH", "pH", "", 7.2, 8.0, ">= 7.2", defv="7.5", dec=1),
                _p("SEM_CNT", "Total Sperm Count", "million/ml", 15, 150, ">= 15 million/ml", dec=1),
                _p("SEM_MOT", "Total Motility (PR + NP)", "%", 40, 100, ">= 40 %", dec=0),
                _p("SEM_PR", "Progressive Motility", "%", 32, 100, ">= 32 %", dec=0),
                _p("SEM_MORPH", "Normal Morphology", "%", 4, 100, ">= 4 %", dec=0),
                _p("SEM_PUS", "Pus Cells", "/hpf", 0, 5, "< 5 /hpf", defv="1-2", itype="text"),
            ],
        },
        {
            "code": "SPUTUM_AFB", "short_name": "AFB", "name": "SPUTUM FOR AFB (ZN STAIN) & GRAM STAIN", "category": "Microbiology & Culture", "price": 250.0, "sort_order": 189,
            "parameters": [
                _qual("AFB_D1", "Sputum AFB (Day 1 / Spot)", "No Acid Fast Bacilli Seen", ["No Acid Fast Bacilli Seen", "AFB Seen (+)", "AFB Seen (++)", "AFB Seen (+++)"]),
                _qual("AFB_D2", "Sputum AFB (Day 2 / Morning)", "No Acid Fast Bacilli Seen", ["No Acid Fast Bacilli Seen", "AFB Seen (+)", "AFB Seen (++)"]),
                _qual("AFB_D3", "Sputum AFB (Day 3)", "No Acid Fast Bacilli Seen", ["No Acid Fast Bacilli Seen", "AFB Seen (+)"]),
                _p("GRAM_ST", "Gram Stain Findings", "", defv="Occasional pus cells & normal flora", itype="text", show_nr=0),
            ],
        },
        {
            "code": "MANTOUX", "short_name": "MT", "name": "MANTOUX TEST (TUBERCULIN SKIN TEST)", "category": "Clinical Pathology", "price": 200.0, "sort_order": 190,
            "parameters": [
                _p("MT_IND", "Induration Diameter (at 48-72 hrs)", "mm", 0, 9, "< 10 mm Negative | >= 10 mm Positive", dec=0),
                _qual("MT_RES", "Mantoux Interpretation", "Negative", ["Negative", "Positive"]),
            ],
        },
        {
            "code": "KOH_MOUNT", "short_name": "KOH", "name": "KOH MOUNT FOR FUNGAL ELEMENTS", "category": "Microbiology & Culture", "price": 200.0, "sort_order": 191,
            "parameters": [_qual("KOH_RES", "KOH Wet Mount Preparation", "No Fungal Elements Seen", ["No Fungal Elements Seen", "Fungal Hyphae Seen", "Budding Yeast Cells Seen"])],
        },
        {
            "code": "ALBERT_STAIN", "short_name": "ALBERT", "name": "ALBERT STAINING REPORT (C. diphtheriae)", "category": "Microbiology & Culture", "price": 250.0, "sort_order": 192,
            "parameters": [_qual("ALB_ST_R", "Metachromatic Granules", "Negative", ["Negative", "Positive for Klebsiella/Diphtheroids", "Corynebacterium diphtheriae Seen"])],
        },
        {
            "code": "BODY_FLUID", "short_name": "FLUID", "name": "BODY FLUID ANALYSIS (CSF / PLEURAL / ASCITIC / SYNOVIAL)", "category": "Clinical Pathology", "price": 750.0, "page_break_before": 1, "sort_order": 193,
            "has_specimen_line": 1, "default_specimen": "Pleural / Ascitic / CSF Fluid", "default_method": "Biochemical & Microscopic Cell Count",
            "parameters": [
                _p("FL_APP", "Colour & Appearance", "", defv="Clear / Straw Coloured", itype="text", show_nr=0),
                _p("FL_PROT", "Fluid Total Protein", "g/dl", 0.0, 2.5, "CSF: 15-45 mg/dl | Transudate < 3.0 g/dl", dec=2),
                _p("FL_GLU", "Fluid Glucose", "mg/dl", 40, 80, "40 - 80 mg/dl", dec=1),
                _p("FL_LDH", "Fluid LDH", "U/L", 0, 200, "< 200 U/L", dec=0),
                _p("FL_ADA", "Fluid ADA (Adenosine Deaminase)", "U/L", 0, 40, "< 40 U/L", dec=1),
                _p("FL_WBC", "Total Leukocyte Count (TLC)", "cells/cmm", 0, 500, "CSF < 5 | Normal < 500 cells/cmm", dec=0),
                _p("FL_POLY", "Polymorphs", "%", 0, 25, "0 - 25 %", dec=0),
                _p("FL_LYM", "Lymphocytes", "%", 0, 100, "%", dec=0),
                _p("FL_CYTO", "Fluid Cytology Impression", "", defv="Benign reactive cells only. No malignant cells seen.", itype="text", show_nr=0),
            ],
        },
        {
            "code": "STONE_ANALYSIS", "short_name": "STONE", "name": "RENAL CALCULI / STONE ANALYSIS", "category": "Clinical Pathology", "price": 900.0, "sort_order": 194,
            "parameters": [
                _qual("STN_OX", "Calcium Oxalate", "Absent", ["Absent", "Present (Major)", "Present (Minor)"]),
                _qual("STN_PH", "Calcium Phosphate", "Absent", ["Absent", "Present"]),
                _qual("STN_UA", "Uric Acid / Urate", "Absent", ["Absent", "Present"]),
                _qual("STN_CY", "Cystine", "Absent", ["Absent", "Present"]),
            ],
        },

        # ---- HEALTH PROFILES & PACKAGES ----
        {
            "code": "ANC_PROFILE", "short_name": "ANC", "name": "ANTENATAL CARE (ANC) PROFILE", "category": "Health Profiles", "price": 1200.0, "page_break_before": 1, "sort_order": 200,
            "parameters": [
                _p("ANC_HB", "Haemoglobin", "gm%", 11.0, 15.0, "11.0 - 15.0 gm%", dec=1),
                _p("ANC_BG", "Blood Group & Rh", "", defv="O Positive", itype="text", show_nr=0),
                _p("ANC_RBS", "Random Blood Sugar", "mg/dl", 70, 140, "70 - 140 mg/dl", dec=0),
                _p("ANC_TSH", "Serum TSH", "µIU/ml", 0.3, 3.0, "Pregnancy Trimester: 0.3 - 3.0 µIU/ml", dec=2),
                _qual("ANC_HIV", "HIV I & II", "Non-Reactive", ["Non-Reactive", "Reactive"]),
                _qual("ANC_HBS", "HBsAg", "Non-Reactive", ["Non-Reactive", "Reactive"]),
                _qual("ANC_VDRL", "VDRL", "Non-Reactive", ["Non-Reactive", "Reactive"]),
            ],
        },
        {
            "code": "PRE_OP_MINOR", "short_name": "PREOP-MIN", "name": "PRE - OPERATIVE PROFILE (MINOR)", "category": "Health Profiles", "price": 950.0, "sort_order": 201,
            "parameters": [
                _p("PM_HB", "Haemoglobin", "gm%", 12.0, 16.0, "12.0 - 16.0 gm%", dec=1),
                _p("PM_BT", "Bleeding Time", "min", 1.0, 5.0, "1.0 - 5.0 min", dec=1),
                _p("PM_CT", "Clotting Time", "min", 3.0, 8.0, "3.0 - 8.0 min", dec=1),
                _p("PM_RBS", "Random Blood Sugar", "mg/dl", 70, 140, "70 - 140 mg/dl", dec=0),
                _qual("PM_HIV", "HIV I & II", "Non-Reactive", ["Non-Reactive", "Reactive"]),
                _qual("PM_HBS", "HBsAg", "Non-Reactive", ["Non-Reactive", "Reactive"]),
            ],
        },
        {
            "code": "PRE_OP_MAJOR", "short_name": "PREOP-MAJ", "name": "PRE - OPERATIVE PROFILE (MAJOR)", "category": "Health Profiles", "price": 2200.0, "page_break_before": 1, "sort_order": 202,
            "parameters": [
                _p("PJ_HB", "Haemoglobin", "gm%", 12.0, 16.0, "12.0 - 16.0 gm%", dec=1),
                _p("PJ_WBC", "Total WBC Count", "/cmm", 4000, 11000, "4000 - 11000 /cmm", dec=0),
                _p("PJ_PLT", "Platelet Count", "/cmm", 150000, 450000, "150000 - 450000 /cmm", dec=0),
                _p("PJ_PT", "Prothrombin Time / INR", "", 0.8, 1.2, "0.8 - 1.2 INR", dec=2),
                _p("PJ_RBS", "Blood Sugar (RBS)", "mg/dl", 70, 140, "70 - 140 mg/dl", dec=0),
                _p("PJ_CREAT", "Serum Creatinine", "mg/dl", 0.6, 1.3, "0.6 - 1.3 mg/dl", dec=2),
                _p("PJ_SGPT", "SGPT (ALT)", "U/L", 5, 40, "5 - 40 U/L", dec=0),
                _qual("PJ_HIV", "HIV I & II", "Non-Reactive", ["Non-Reactive", "Reactive"]),
                _qual("PJ_HBS", "HBsAg", "Non-Reactive", ["Non-Reactive", "Reactive"]),
                _qual("PJ_HCV", "Anti-HCV", "Non-Reactive", ["Non-Reactive", "Reactive"]),
            ],
        },
        {
            "code": "ARTHRITIS_PROF", "short_name": "ARTHRITIS", "name": "ARTHRITIS PROFILE (CRP, RA, ASO, URIC ACID, ANA)", "category": "Health Profiles", "price": 1800.0, "sort_order": 203,
            "parameters": [
                _p("ART_CRP", "CRP Quantitative", "mg/L", 0, 6, "< 6.0 mg/L", dec=1),
                _p("ART_RA", "RA Factor", "IU/ml", 0, 14, "< 14 IU/ml", dec=1),
                _p("ART_ASO", "ASO Titre", "IU/ml", 0, 200, "< 200 IU/ml", dec=0),
                _p("ART_UA", "Serum Uric Acid", "mg/dl", 3.0, 7.2, "3.0 - 7.2 mg/dl", dec=1),
                _p("ART_ESR", "ESR (1 Hr)", "mm/hr", 0, 20, "0 - 20 mm/hr", dec=0),
            ],
        },
        {
            "code": "FULL_BODY_PKG", "short_name": "FULLBODY", "name": "FULL BODY HEALTH CHECKUP PACKAGE (ALL-IN-ONE)", "category": "Health Profiles", "price": 2499.0, "page_break_before": 1, "sort_order": 204,
            "parameters": [
                _p("FB_HB", "Haemoglobin", "gm%", 12.0, 16.0, "12.0 - 16.0 gm%", dec=1),
                _p("FB_WBC", "WBC Count", "/cmm", 4000, 11000, "4000 - 11000 /cmm", dec=0),
                _p("FB_FBS", "Fasting Blood Sugar", "mg/dl", 70, 110, "70 - 110 mg/dl", dec=0),
                _p("FB_HBA1C", "HbA1c", "%", 4.0, 5.6, "4.0 - 5.6 %", dec=1),
                _p("FB_CHOL", "Total Cholesterol", "mg/dl", 120, 200, "< 200 mg/dl", dec=0),
                _p("FB_SGPT", "SGPT (ALT)", "U/L", 5, 40, "5 - 40 U/L", dec=0),
                _p("FB_CREAT", "Serum Creatinine", "mg/dl", 0.6, 1.3, "0.6 - 1.3 mg/dl", dec=2),
                _p("FB_TSH", "Serum TSH", "µIU/ml", 0.35, 5.5, "0.35 - 5.5 µIU/ml", dec=2),
                _p("FB_VITD", "Vitamin D3", "ng/ml", 30, 100, "30 - 100 ng/ml", dec=1),
                _p("FB_B12", "Vitamin B12", "pg/ml", 211, 911, "211 - 911 pg/ml", dec=0),
            ],
        },

        # ---- MICROBIOLOGY / CULTURE & SENSITIVITY REPORTS (F7) ----
        _culture_panel("CS_GENERAL", "C/S", "CULTURE & ANTIBIOTIC SENSITIVITY REPORT", "Swab / Clinical Specimen", 550.0, 210),
        _culture_panel("CS_URINE", "CS-URINE", "URINE CULTURE & SENSITIVITY", "Mid-Stream Urine", 550.0, 211),
        _culture_panel("CS_BLOOD", "CS-BLOOD", "BLOOD CULTURE & SENSITIVITY (BACTEC)", "Whole Blood", 850.0, 212),
        _culture_panel("CS_PUS", "CS-PUS", "PUS / WOUND SWAB CULTURE & SENSITIVITY", "Pus / Wound Swab", 550.0, 213),
        _culture_panel("CS_SPUTUM", "CS-SPUTUM", "SPUTUM CULTURE & SENSITIVITY", "Sputum", 550.0, 214),
        _culture_panel("CS_THROAT", "CS-THROAT", "THROAT SWAB CULTURE & SENSITIVITY", "Throat Swab", 550.0, 215),
        _culture_panel("CS_STOOL", "CS-STOOL", "STOOL CULTURE & SENSITIVITY", "Stool", 550.0, 216),
        _culture_panel("CS_AEROBIC", "AEROBIC", "AEROBIC CULTURE & SENSITIVITY", "Clinical Specimen", 600.0, 217),
        _culture_panel("GROWTH_GNB", "GNB-CS", "CULTURE GROWTH FORMAT (GNB)", "Clinical Specimen", 550.0, 218),
        _culture_panel("GROWTH_GPC", "GPC-CS", "CULTURE GROWTH FORMAT (GPC)", "Clinical Specimen", 550.0, 219),

        # ---- HISTOPATHOLOGY / BIOPSY / CYTOLOGY REPORTS (F6 HP TEST) ----
        _hp_panel("HP_BIOPSY", "BIOPSY", "HISTOPATHOLOGY REPORT (SMALL BIOPSY)", "Tissue Biopsy in Formalin", 800.0, 230),
        _hp_panel("HP_LARGE", "HP-LARGE", "HISTOPATHOLOGY REPORT (LARGE SPECIMEN)", "Large Resected Specimen", 1400.0, 231),
        _hp_panel("HP_BONE_MARROW", "BM-BIOPSY", "BONE MARROW ASPIRATION & BIOPSY", "Bone Marrow Core & Aspirate", 1800.0, 232),
        _hp_panel("HP_FNAC", "FNAC", "FINE NEEDLE ASPIRATION CYTOLOGY (FNAC)", "FNAC Smears", 700.0, 233),
        _hp_panel("HP_PAP_SMEAR", "PAP", "PAP SMEAR CERVICAL CYTOLOGY (BETHESDA)", "Cervical Smear", 600.0, 234, "Negative for intraepithelial lesion or malignancy (NILM)."),
        _hp_panel("HP_CYTOLOGY", "CYTO", "CYTOLOGY / FLUID CYTOLOGY / CELL BLOCK", "Fluid / Smears", 750.0, 235),
        _hp_panel("HP_BREAST_TRUCUT", "TRUCUT", "BREAST TRU-CUT BIOPSY HISTOPATHOLOGY", "Breast Tru-Cut Core Biopsy", 1100.0, 236),
        _hp_panel("HP_PHYLLODES", "PHYLLODES", "BREAST EXCISION (PHYLLODES / FIBROADENOMA)", "Breast Lumpectomy Specimen", 1200.0, 237),
        _hp_panel("HP_MASTECTOMY", "MASTECT", "MASTECTOMY SPECIMEN HISTOPATHOLOGY", "Radical / Modified Mastectomy Specimen", 1800.0, 238),
        _hp_panel("HP_LUMPECTOMY", "LUMPECT", "LUMPECTOMY SPECIMEN HISTOPATHOLOGY", "Breast Lump Excision Specimen", 1200.0, 239),
        _hp_panel("HP_UTERUS_CERVIX", "TAH-HP", "HYSTERECTOMY (UTERUS WITH CERVIX) HISTOPATHOLOGY", "Uterus with Cervix Specimen", 1500.0, 240),
        _hp_panel("HP_CERVIX", "CERVIX", "CERVIX BIOPSY HISTOPATHOLOGY", "Cervical Punch Biopsy", 850.0, 241),
        _hp_panel("HP_OVARY", "OVARY", "OVARIAN CYST / OOPHORECTOMY HISTOPATHOLOGY", "Ovarian Specimen", 1100.0, 242),
        _hp_panel("HP_ECTOPIC", "ECTOPIC", "ECTOPIC PREGNANCY SPECIMEN HISTOPATHOLOGY", "Fallopian Tube & Products of Conception", 1000.0, 243),
        _hp_panel("HP_GALLBLADDER", "GB-HP", "GALL BLADDER (CHOLECYSTECTOMY) HISTOPATHOLOGY", "Gall Bladder Specimen", 950.0, 244, "Chronic Calculous Cholecystitis. No evidence of dysplasia or malignancy."),
        _hp_panel("HP_APPENDIX", "APPX-HP", "APPENDIX (APPENDICECTOMY) HISTOPATHOLOGY", "Appendix Specimen", 850.0, 245, "Chronic / Acute Appendicitis."),
        _hp_panel("HP_STOMACH", "STOMACH", "STOMACH / GASTRIC BIOPSY HISTOPATHOLOGY", "Gastric Biopsy / Specimen", 950.0, 246),
        _hp_panel("HP_COLON", "COLON", "COLON RESECTION HISTOPATHOLOGY", "Colectomy Specimen", 1600.0, 247),
        _hp_panel("HP_PANCREAS", "PANCREAS", "PANCREAS HISTOPATHOLOGY", "Pancreatic Specimen", 1800.0, 248),
        _hp_panel("HP_NEPHRECTOMY", "NEPHRECT", "NEPHRECTOMY SPECIMEN HISTOPATHOLOGY", "Kidney Nephrectomy Specimen", 1600.0, 249),
        _hp_panel("HP_ORCHIDECTOMY", "ORCHID", "ORCHIDECTOMY SPECIMEN HISTOPATHOLOGY", "Testicular Specimen", 1300.0, 250),
        _hp_panel("HP_MANDIBLE", "MANDIBLE", "MANDIBULECTOMY SPECIMEN HISTOPATHOLOGY", "Mandibulectomy Specimen", 1800.0, 251),
        _hp_panel("HP_GLOSSECTOMY", "GLOSSECT", "GLOSSECTOMY REPORT HISTOPATHOLOGY", "Tongue Excision Specimen", 1600.0, 252),
        _hp_panel("HP_THYROID", "THYROID-HP", "THYROIDECTOMY HISTOPATHOLOGY", "Thyroid Lobectomy Specimen", 1400.0, 253),
        _hp_panel("HP_ORAL_CAVITY", "ORAL-HP", "ORAL CAVITY BIOPSY HISTOPATHOLOGY", "Oral Mucosa Biopsy", 900.0, 254),
        _hp_panel("HP_PILES", "PILES-HP", "HAEMORRHOIDS (PILES) HISTOPATHOLOGY", "Haemorrhoidectomy Tissue", 850.0, 255),
        _hp_panel("HP_EPIDERMAL_CYST", "EPCYST", "EPIDERMAL / SEBACEOUS CYST HISTOPATHOLOGY", "Excised Cystic Lesion", 800.0, 256),
        _hp_panel("HP_GCT", "GCT-HP", "GIANT CELL TUMOR / BONE HISTOPATHOLOGY", "Bone / Soft Tissue Curettage", 1200.0, 257),
        _hp_panel("HP_AVN", "AVN-HP", "AVASCULAR NECROSIS FEMORAL HEAD", "Femoral Head Specimen", 1200.0, 258),
        _hp_panel("HP_PROLAPSE_INT", "INTEST", "PROLAPSED INTESTINE / BOWEL HISTOPATHOLOGY", "Resected Bowel Segment", 1400.0, 259),

        # ---- SPECIAL / NARRATIVE / OTHER REPORTS (F8) ----
        _narrative_panel("PS_COMMENTS", "PS", "PERIPHERAL SMEAR FOR COMMENTS", "Haematology", "EDTA Whole Blood", "Normocytic normochromic RBCs. WBCs adequate in number and morphology. Platelets adequate.", 250.0, 270),
        _narrative_panel("CML_SMEAR", "CML", "PERIPHERAL SMEAR FOR CML / BLAST EVALUATION", "Haematology", "EDTA Whole Blood", "Detailed differential morphology and blast evaluation correlated with clinical findings.", 400.0, 271),
        _narrative_panel("KARYO_BLOOD", "KARYO-PB", "KARYOTYPE - PERIPHERAL BLOOD", "Cytogenetics", "Sodium Heparin Blood", "46,XX / 46,XY normal chromosomal complement analyzed in 20 metaphases.", 3500.0, 272),
        _narrative_panel("KARYO_POC", "KARYO-POC", "KARYOTYPE - PRODUCTS OF CONCEPTION (POC)", "Cytogenetics", "POC Tissue in Saline", "Chromosomal analysis on cultured villi.", 4500.0, 273),
        _narrative_panel("KARYO_PLACENTAL", "KARYO-PLAC", "KARYOTYPE - PLACENTAL / CHORIONIC VILLI", "Cytogenetics", "Placental Villi in Saline", "46,XX / 46,XY normal chromosomal complement.", 4500.0, 274),
        _narrative_panel("THERAPEUTIC_DRUG", "TDM", "THERAPEUTIC DRUG ASSAY", "Special Chemistry", "Serum", "Drug concentration within therapeutic reference range.", 1400.0, 275),
        _narrative_panel("SPIROMETRY", "PFT", "SPIROMETRY / PULMONARY FUNCTION REPORT", "Other Reports", "", "Normal spirometric study.", 700.0, 276),
        _narrative_panel("AUDIOMETRY", "AUDIO", "AUDIOMETRY REPORT (PURE TONE)", "Other Reports", "", "Bilateral hearing sensitivity within normal limits.", 600.0, 277),

        # ---- ADDITIONAL VIDEO CATALOG TESTS (STANDALONE & PROFILES) ----
        {
            "code": "WBC_ONLY", "short_name": "TLC", "name": "TOTAL WBC COUNT (TLC)", "category": "Haematology", "price": 100.0, "sort_order": 39,
            "parameters": [_p("WBC_S_V", "Total Leukocyte Count (WBC)", "/cmm", 4000, 11000, "4000 - 11000 /cmm", dec=0, mcode="WBC")],
        },
        {
            "code": "MALARIA_SMEAR", "short_name": "MP", "name": "MALARIAL PARASITE (MP SMEAR)", "category": "Haematology", "price": 150.0, "sort_order": 59,
            "parameters": [_qual("MP_SM_V", "Malarial Parasite (Thick & Thin Smear)", "MP Not Seen", ["MP Not Seen", "P. Vivax Ring/Trophozoite Seen (+)", "P. Vivax Seen (++)", "P. Falciparum Ring Seen (+)", "P. Falciparum Seen (++)"])],
        },
        {
            "code": "FDP", "short_name": "FDP", "name": "FDP (FIBRIN DEGRADATION PRODUCTS)", "category": "Coagulation", "price": 1100.0, "sort_order": 52,
            "parameters": [
                _p("FDP_VAL", "Serum FDP Quantitative", "µg/ml", 0, 5.0, "< 5.0 µg/ml", dec=1),
                _qual("FDP_QUAL", "FDP Qualitative", "Negative", ["Negative", "Positive"]),
            ],
        },
        {
            "code": "FBS_ONLY", "short_name": "FBS", "name": "FASTING BLOOD SUGAR (FBS)", "category": "Biochemistry", "price": 70.0, "sort_order": 71,
            "parameters": [_p("FBS_S_V", "Fasting Blood Sugar (Plasma)", "mg/dl", 70, 110, "70 - 110 mg/dl", dec=1, mcode="GLU-F")],
        },
        {
            "code": "PPBS_ONLY", "short_name": "PPBS", "name": "POST PRANDIAL BLOOD SUGAR (PPBS)", "category": "Biochemistry", "price": 70.0, "sort_order": 72,
            "parameters": [_p("PPBS_S_V", "Post Prandial Blood Sugar (2 Hr)", "mg/dl", 70, 140, "70 - 140 mg/dl", dec=1, mcode="GLU-PP")],
        },
        {
            "code": "RBS_ONLY", "short_name": "RBS", "name": "RANDOM BLOOD SUGAR (RBS)", "category": "Biochemistry", "price": 70.0, "sort_order": 73,
            "parameters": [_p("RBS_S_V", "Random Blood Sugar", "mg/dl", 70, 140, "70 - 140 mg/dl", dec=1, mcode="GLU-R")],
        },
        {
            "code": "SERUM_ALBUMIN", "short_name": "ALB", "name": "SERUM ALBUMIN", "category": "Biochemistry", "price": 150.0, "sort_order": 82,
            "parameters": [_p("ALB_S_V", "Serum Albumin", "g/dl", 3.5, 5.2, "3.5 - 5.2 g/dl", dec=2, mcode="ALB")],
        },
        {
            "code": "SERUM_SODIUM", "short_name": "NA", "name": "SERUM SODIUM (Na+)", "category": "Biochemistry", "price": 150.0, "sort_order": 89,
            "parameters": [_p("NA_S_V", "Serum Sodium (Na+)", "mmol/L", 136, 145, "136 - 145 mmol/L", dec=1, mcode="NA")],
        },
        {
            "code": "SERUM_POTASSIUM", "short_name": "K", "name": "SERUM POTASSIUM (K+)", "category": "Biochemistry", "price": 150.0, "sort_order": 89,
            "parameters": [_p("K_S_V", "Serum Potassium (K+)", "mmol/L", 3.5, 5.1, "3.5 - 5.1 mmol/L", dec=2, mcode="K")],
        },
        {
            "code": "SERUM_CHLORIDE", "short_name": "CL", "name": "SERUM CHLORIDE (Cl-)", "category": "Biochemistry", "price": 150.0, "sort_order": 89,
            "parameters": [_p("CL_S_V", "Serum Chloride (Cl-)", "mmol/L", 98, 107, "98 - 107 mmol/L", dec=1, mcode="CL")],
        },
        {
            "code": "TIBC_ONLY", "short_name": "TIBC", "name": "SERUM TIBC (TOTAL IRON BINDING CAPACITY)", "category": "Biochemistry", "price": 450.0, "sort_order": 104,
            "parameters": [_p("TIBC_S_V", "Total Iron Binding Capacity (TIBC)", "µg/dl", 250, 450, "250 - 450 µg/dl", dec=1)],
        },
        {
            "code": "IRON_TIBC", "short_name": "FE-TIBC", "name": "SERUM IRON & TIBC", "category": "Biochemistry", "price": 700.0, "sort_order": 104,
            "parameters": [
                _p("IT_FE", "Serum Iron", "µg/dl", 60, 170, "60 - 170 µg/dl", dec=1),
                _p("IT_TIBC", "Serum TIBC", "µg/dl", 250, 450, "250 - 450 µg/dl", dec=1),
                _p("IT_SAT", "Transferrin Saturation", "%", 15, 50, "15 - 50 %", formula="({IT_FE} * 100) / {IT_TIBC}", dec=1),
            ],
        },
        {
            "code": "SERUM_ACETONE", "short_name": "ACETONE", "name": "SERUM ACETONE / KETONE BODIES", "category": "Biochemistry", "price": 250.0, "sort_order": 106,
            "parameters": [_qual("ACET_R", "Serum Ketone / Acetone", "Negative", ["Negative", "Weakly Positive", "Strongly Positive"])],
        },
        {
            "code": "ESTROGEN", "short_name": "E2", "name": "SERUM ESTRADIOL (E2 / ESTROGEN)", "category": "Endocrinology", "price": 750.0, "sort_order": 127,
            "parameters": [_p("E2_VAL", "Serum Estradiol (E2)", "pg/ml", 12, 350, "Follicular: 12-166 | Mid-cycle: 85-498 | Luteal: 43-211 pg/ml", dec=1)],
        },
        {
            "code": "HBEAG", "short_name": "HBEAG", "name": "HBeAg (HEPATITIS B e ANTIGEN)", "category": "Serology", "price": 850.0, "sort_order": 146,
            "parameters": [_qual("HBEAG_R", "HBeAg (Hepatitis B e Antigen)", "Non-Reactive", ["Non-Reactive", "Reactive"])],
        },
        {
            "code": "ANTI_HAV", "short_name": "HAV", "name": "ANTI - HAV IgM (HEPATITIS A)", "category": "Serology", "price": 900.0, "sort_order": 147,
            "parameters": [_qual("AHAV_R", "Anti-HAV IgM Antibody", "Non-Reactive", ["Non-Reactive", "Reactive"])],
        },
        {
            "code": "ANTI_HEV", "short_name": "HEV", "name": "ANTI - HEV IgM (HEPATITIS E)", "category": "Serology", "price": 900.0, "sort_order": 147,
            "parameters": [_qual("AHEV_R", "Anti-HEV IgM Antibody", "Non-Reactive", ["Non-Reactive", "Reactive"])],
        },
        {
            "code": "EBV", "short_name": "EBV", "name": "EPSTEIN - BARR VIRUS (EBV) VCA IgM", "category": "Serology", "price": 1400.0, "sort_order": 158,
            "parameters": [_qual("EBV_R", "EBV VCA IgM Antibody", "Negative", ["Negative", "Equivocal", "Positive"])],
        },
        {
            "code": "TOTAL_IGE", "short_name": "IGE", "name": "SERUM TOTAL IgE", "category": "Immunology", "price": 750.0, "sort_order": 163,
            "parameters": [_p("IGE_ONLY_V", "Total Serum IgE", "IU/ml", 0, 100, "< 100 IU/ml", dec=1)],
        },
        {
            "code": "SPOT_URINE_PROT", "short_name": "UPCR", "name": "SPOT URINE PROTEIN / CREATININE RATIO", "category": "Renal / Urine", "price": 450.0, "sort_order": 115,
            "parameters": [
                _p("SUP_PROT", "Spot Urine Protein", "mg/dl", 0, 15, "< 15 mg/dl", dec=1),
                _p("SUP_CR", "Spot Urine Creatinine", "mg/dl", 20, 320, "20 - 320 mg/dl", dec=1),
                _p("SUP_RAT", "Protein / Creatinine Ratio", "mg/mg", 0, 0.2, "< 0.2 mg/mg", formula="{SUP_PROT} / {SUP_CR}", dec=2),
            ],
        },
        {
            "code": "URINE_BS_BP", "short_name": "U-BSBP", "name": "URINE FOR BILE SALTS & BILE PIGMENTS", "category": "Clinical Pathology", "price": 80.0, "sort_order": 185,
            "parameters": [
                _qual("UB_BS", "Bile Salts (Hay's Test)", "Absent", ["Absent", "Present"]),
                _qual("UB_BP", "Bile Pigments (Fouchet's Test)", "Absent", ["Absent", "Present"]),
            ],
        },
        {
            "code": "URINE_ALB_SUG", "short_name": "U-ALBSUG", "name": "URINE FOR ALBUMIN & SUGAR", "category": "Clinical Pathology", "price": 60.0, "sort_order": 185,
            "parameters": [
                _qual("UAS_ALB", "Urine Albumin", "Nil", ["Nil", "Trace", "+", "++", "+++"]),
                _qual("UAS_SUG", "Urine Sugar", "Nil", ["Nil", "Trace", "+", "++", "+++"]),
            ],
        },
        {
            "code": "STOOL_ROTAVIRUS", "short_name": "ROTA", "name": "STOOL FOR ROTAVIRUS ANTIGEN", "category": "Clinical Pathology", "price": 650.0, "sort_order": 187,
            "parameters": [_qual("ROTA_R", "Rotavirus Antigen (Stool)", "Negative", ["Negative", "Positive"])],
        },
        {
            "code": "STOOL_HANGING_DROP", "short_name": "HANG-DRP", "name": "STOOL FOR HANGING DROP (VIBRIO CHOLERAE)", "category": "Microbiology & Culture", "price": 150.0, "sort_order": 187,
            "parameters": [_qual("SHD_R", "Hanging Drop Motility", "Negative", ["Negative", "Positive (Darting Motility Seen)"])],
        },
        {
            "code": "GRAM_STAIN", "short_name": "GRAM", "name": "GRAM STAINING REPORT", "category": "Microbiology & Culture", "price": 200.0, "sort_order": 189,
            "has_specimen_line": 1, "default_specimen": "Clinical Smear / Fluid", "default_method": "Gram Stain Microscopy",
            "parameters": [
                _p("GS_PUS", "Pus Cells", "/OIF", defv="Occasional pus cells seen", itype="text", show_nr=0),
                _p("GS_ORG", "Organisms / Bacteria Seen", "", defv="No bacteria seen", itype="text", show_nr=0),
            ],
        },
        {
            "code": "AFB_FLUID", "short_name": "AFB-FL", "name": "BODY FLUID FOR AFB (ZN STAIN)", "category": "Microbiology & Culture", "price": 250.0, "sort_order": 190,
            "has_specimen_line": 1, "default_specimen": "Body Fluid", "default_method": "Ziehl-Neelsen Stain",
            "parameters": [_qual("AFBF_R", "Acid Fast Bacilli (AFB)", "No Acid Fast Bacilli Seen", ["No Acid Fast Bacilli Seen", "AFB Seen (+)", "AFB Seen (++ )"])],
        },
        {
            "code": "FLUID_ADA", "short_name": "FL-ADA", "name": "BODY FLUID ADA & CYTOLOGY", "category": "Clinical Pathology", "price": 800.0, "sort_order": 193,
            "has_specimen_line": 1, "default_specimen": "Pleural / Ascitic Fluid", "default_method": "Colorimetric / Microscopy",
            "parameters": [
                _p("FLA_ADA", "Fluid ADA Level", "U/L", 0, 40, "< 40 U/L", dec=1),
                _p("FLA_CELL", "Total Cell Count", "cells/cmm", 0, 500, "< 500 cells/cmm", dec=0),
                _p("FLA_CYTO", "Cytology Impression", "", defv="Predominantly lymphocytes. No malignant cells seen.", itype="text", show_nr=0),
            ],
        },
        {
            "code": "PLEURAL_FLUID", "short_name": "PLEURAL", "name": "PLEURAL FLUID EXAMINATION", "category": "Clinical Pathology", "price": 750.0, "page_break_before": 1, "sort_order": 193,
            "has_specimen_line": 1, "default_specimen": "Pleural Fluid", "default_method": "Biochemical & Microscopic",
            "parameters": [
                _p("PF_APP", "Appearance", "", defv="Straw coloured, clear", itype="text", show_nr=0),
                _p("PF_PROT", "Protein", "g/dl", 0, 3.0, "Transudate < 3.0 g/dl", dec=2),
                _p("PF_GLU", "Glucose", "mg/dl", 40, 80, "40 - 80 mg/dl", dec=1),
                _p("PF_LDH", "Fluid LDH", "U/L", 0, 200, "< 200 U/L", dec=0),
                _p("PF_ADA", "Fluid ADA", "U/L", 0, 40, "< 40 U/L", dec=1),
                _p("PF_WBC", "Total WBC Count", "cells/cmm", 0, 500, "< 500 cells/cmm", dec=0),
            ],
        },
        {
            "code": "ASCITIC_FLUID", "short_name": "ASCITIC", "name": "ASCITIC FLUID EXAMINATION", "category": "Clinical Pathology", "price": 750.0, "page_break_before": 1, "sort_order": 193,
            "has_specimen_line": 1, "default_specimen": "Ascitic Fluid", "default_method": "Biochemical & Microscopic",
            "parameters": [
                _p("AF_APP", "Appearance", "", defv="Clear / Straw coloured", itype="text", show_nr=0),
                _p("AF_PROT", "Total Protein", "g/dl", 0, 2.5, "< 2.5 g/dl", dec=2),
                _p("AF_ALB", "Ascitic Albumin", "g/dl", 0, 2.5, "Compare with serum for SAAG", dec=2),
                _p("AF_GLU", "Glucose", "mg/dl", 50, 100, "50 - 100 mg/dl", dec=1),
                _p("AF_ADA", "Fluid ADA", "U/L", 0, 40, "< 40 U/L", dec=1),
                _p("AF_WBC", "Total Cell Count", "cells/cmm", 0, 250, "PMN < 250 cells/cmm", dec=0),
            ],
        },
        {
            "code": "CSF_FLUID", "short_name": "CSF", "name": "CSF (CEREBROSPINAL FLUID) EXAMINATION", "category": "Clinical Pathology", "price": 850.0, "page_break_before": 1, "sort_order": 193,
            "has_specimen_line": 1, "default_specimen": "Cerebrospinal Fluid (CSF)", "default_method": "Biochemical & Microscopic",
            "parameters": [
                _p("CSF_APP", "Colour & Appearance", "", defv="Clear, colourless (Watery)", itype="text", show_nr=0),
                _p("CSF_PROT", "CSF Protein", "mg/dl", 15, 45, "15 - 45 mg/dl", dec=1),
                _p("CSF_GLU", "CSF Glucose", "mg/dl", 40, 70, "40 - 70 mg/dl", dec=1),
                _p("CSF_CL", "CSF Chloride", "mmol/L", 118, 132, "118 - 132 mmol/L", dec=1),
                _p("CSF_ADA", "CSF ADA", "U/L", 0, 10, "< 10 U/L", dec=1),
                _p("CSF_CELL", "CSF Cell Count", "cells/cmm", 0, 5, "0 - 5 Lymphocytes/cmm", dec=0),
            ],
        },
        {
            "code": "BASIC_PROFILE", "short_name": "BASIC", "name": "BASIC HEALTH CHECKUP PROFILE", "category": "Health Profiles", "price": 999.0, "page_break_before": 1, "sort_order": 198,
            "parameters": [
                _p("BP_HB", "Haemoglobin", "gm%", 12.0, 16.0, "12.0 - 16.0 gm%", dec=1),
                _p("BP_WBC", "WBC Count", "/cmm", 4000, 11000, "4000 - 11000 /cmm", dec=0),
                _p("BP_FBS", "Fasting Blood Sugar", "mg/dl", 70, 110, "70 - 110 mg/dl", dec=0),
                _p("BP_CHOL", "Total Cholesterol", "mg/dl", 120, 200, "< 200 mg/dl", dec=0),
                _p("BP_SGPT", "SGPT (ALT)", "U/L", 5, 40, "5 - 40 U/L", dec=0),
                _p("BP_CR", "Serum Creatinine", "mg/dl", 0.6, 1.3, "0.6 - 1.3 mg/dl", dec=2),
            ],
        },
        {
            "code": "DIAGNOSTIC_PROFILE", "short_name": "DIAG-P", "name": "GENERAL DIAGNOSTIC PROFILE", "category": "Health Profiles", "price": 1400.0, "page_break_before": 1, "sort_order": 199,
            "parameters": [
                _p("DPF_HB", "Haemoglobin", "gm%", 12.0, 16.0, "12.0 - 16.0 gm%", dec=1),
                _p("DPF_WBC", "WBC Count", "/cmm", 4000, 11000, "4000 - 11000 /cmm", dec=0),
                _p("DPF_PLT", "Platelet Count", "/cmm", 150000, 450000, "150000 - 450000 /cmm", dec=0),
                _p("DPF_ESR", "ESR", "mm/hr", 0, 20, "0 - 20 mm/hr", dec=0),
                _p("DPF_RBS", "Blood Sugar (RBS)", "mg/dl", 70, 140, "70 - 140 mg/dl", dec=0),
                _p("DPF_CR", "Serum Creatinine", "mg/dl", 0.6, 1.3, "0.6 - 1.3 mg/dl", dec=2),
                _p("DPF_SGPT", "SGPT (ALT)", "U/L", 5, 40, "5 - 40 U/L", dec=0),
                _p("DPF_TSH", "Serum TSH", "µIU/ml", 0.35, 5.5, "0.35 - 5.5 µIU/ml", dec=2),
            ],
        },
        {
            "code": "BIOCHEM_PROFILE", "short_name": "BIOCHEM", "name": "BIOCHEMISTRY PROFILE (LFT + KFT + SUGAR + LIPID)", "category": "Health Profiles", "price": 1600.0, "page_break_before": 1, "sort_order": 199,
            "parameters": [
                _p("BC_GLU", "Blood Glucose", "mg/dl", 70, 110, "70 - 110 mg/dl", dec=0),
                _p("BC_UREA", "Blood Urea", "mg/dl", 15, 45, "15 - 45 mg/dl", dec=1),
                _p("BC_CR", "Serum Creatinine", "mg/dl", 0.6, 1.3, "0.6 - 1.3 mg/dl", dec=2),
                _p("BC_BIL", "Bilirubin Total", "mg/dl", 0.2, 1.2, "0.2 - 1.2 mg/dl", dec=2),
                _p("BC_SGOT", "SGOT (AST)", "U/L", 5, 40, "5 - 40 U/L", dec=0),
                _p("BC_SGPT", "SGPT (ALT)", "U/L", 5, 40, "5 - 40 U/L", dec=0),
                _p("BC_CHOL", "Total Cholesterol", "mg/dl", 120, 200, "< 200 mg/dl", dec=0),
                _p("BC_TG", "Triglycerides", "mg/dl", 50, 150, "< 150 mg/dl", dec=0),
            ],
        },
        {
            "code": "PRE_OP_ESI", "short_name": "PREOP-ESI", "name": "PRE - OPERATIVE PROFILE (ESI / CGHS)", "category": "Health Profiles", "price": 1100.0, "sort_order": 201,
            "parameters": [
                _p("PE_HB", "Haemoglobin", "gm%", 12.0, 16.0, "12.0 - 16.0 gm%", dec=1),
                _p("PE_BT", "Bleeding Time", "min", 1.0, 5.0, "1.0 - 5.0 min", dec=1),
                _p("PE_CT", "Clotting Time", "min", 3.0, 8.0, "3.0 - 8.0 min", dec=1),
                _p("PE_RBS", "Random Blood Sugar", "mg/dl", 70, 140, "70 - 140 mg/dl", dec=0),
                _p("PE_CR", "Serum Creatinine", "mg/dl", 0.6, 1.3, "0.6 - 1.3 mg/dl", dec=2),
                _qual("PE_HIV", "HIV I & II", "Non-Reactive", ["Non-Reactive", "Reactive"]),
                _qual("PE_HBS", "HBsAg", "Non-Reactive", ["Non-Reactive", "Reactive"]),
            ],
        },
        {
            "code": "BODY_PROFILE_1", "short_name": "BODY-1", "name": "BODY PROFILE - 1 (WELLNESS)", "category": "Health Profiles", "price": 1299.0, "page_break_before": 1, "sort_order": 205,
            "parameters": [
                _p("B1_HB", "Haemoglobin", "gm%", 12.0, 16.0, "12.0 - 16.0 gm%", dec=1),
                _p("B1_FBS", "Fasting Blood Sugar", "mg/dl", 70, 110, "70 - 110 mg/dl", dec=0),
                _p("B1_CHOL", "Total Cholesterol", "mg/dl", 120, 200, "< 200 mg/dl", dec=0),
                _p("B1_CR", "Serum Creatinine", "mg/dl", 0.6, 1.3, "0.6 - 1.3 mg/dl", dec=2),
                _p("B1_SGPT", "SGPT (ALT)", "U/L", 5, 40, "5 - 40 U/L", dec=0),
                _p("B1_TSH", "Serum TSH", "µIU/ml", 0.35, 5.5, "0.35 - 5.5 µIU/ml", dec=2),
            ],
        },
        {
            "code": "BODY_PROFILE_2", "short_name": "BODY-2", "name": "BODY PROFILE - 2 (EXECUTIVE)", "category": "Health Profiles", "price": 1999.0, "page_break_before": 1, "sort_order": 206,
            "parameters": [
                _p("B2_HB", "Haemoglobin", "gm%", 12.0, 16.0, "12.0 - 16.0 gm%", dec=1),
                _p("B2_HBA1C", "HbA1c", "%", 4.0, 5.6, "4.0 - 5.6 %", dec=1),
                _p("B2_TG", "Triglycerides", "mg/dl", 50, 150, "< 150 mg/dl", dec=0),
                _p("B2_BIL", "Bilirubin Total", "mg/dl", 0.2, 1.2, "0.2 - 1.2 mg/dl", dec=2),
                _p("B2_CR", "Serum Creatinine", "mg/dl", 0.6, 1.3, "0.6 - 1.3 mg/dl", dec=2),
                _p("B2_UA", "Serum Uric Acid", "mg/dl", 3.0, 7.2, "3.0 - 7.2 mg/dl", dec=1),
                _p("B2_TSH", "Serum TSH", "µIU/ml", 0.35, 5.5, "0.35 - 5.5 µIU/ml", dec=2),
            ],
        },
        {
            "code": "BODY_PROFILE_3", "short_name": "BODY-3", "name": "BODY PROFILE - 3 (SENIOR COMPREHENSIVE)", "category": "Health Profiles", "price": 2999.0, "page_break_before": 1, "sort_order": 207,
            "parameters": [
                _p("B3_HB", "Haemoglobin", "gm%", 12.0, 16.0, "12.0 - 16.0 gm%", dec=1),
                _p("B3_HBA1C", "HbA1c", "%", 4.0, 5.6, "4.0 - 5.6 %", dec=1),
                _p("B3_CHOL", "Total Cholesterol", "mg/dl", 120, 200, "< 200 mg/dl", dec=0),
                _p("B3_CR", "Serum Creatinine", "mg/dl", 0.6, 1.3, "0.6 - 1.3 mg/dl", dec=2),
                _p("B3_CA", "Serum Calcium", "mg/dl", 8.6, 10.2, "8.6 - 10.2 mg/dl", dec=2),
                _p("B3_VITD", "Vitamin D3", "ng/ml", 30, 100, "30 - 100 ng/ml", dec=1),
                _p("B3_B12", "Vitamin B12", "pg/ml", 211, 911, "211 - 911 pg/ml", dec=0),
                _p("B3_TSH", "Serum TSH", "µIU/ml", 0.35, 5.5, "0.35 - 5.5 µIU/ml", dec=2),
            ],
        },
        _culture_panel("CS_MILK", "CS-MILK", "MILK / BREAST MILK CULTURE & SENSITIVITY", "Breast Milk", 550.0, 219),
        _hp_panel("HP_FIBROADENOMA", "FIBROADEN", "FIBROADENOMA BREAST HISTOPATHOLOGY", "Excised Breast Lump", 1000.0, 237, "Benign Fibroadenoma of Breast. No evidence of malignancy."),
        _hp_panel("HP_WELL_DIFF_SCC", "SCC-HP", "WELL DIFFERENTIATED SQUAMOUS CELL CARCINOMA", "Tissue Biopsy Specimen", 1400.0, 258, "Well Differentiated Squamous Cell Carcinoma."),
        _hp_panel("HP_PERFORATED_INT", "PERF-INT", "PERFORATED INTESTINE HISTOPATHOLOGY", "Resected Perforated Bowel Segment", 1400.0, 259),

        # ---- BILLING / SERVICE CHARGES ----
        {
            "code": "CHG_VISIT", "short_name": "VISIT", "name": "HOME VISIT CHARGES", "category": "Service Charges", "panel_type": "CHARGE",
            "price": 100.0, "show_unit_column": 0, "sort_order": 900, "parameters": [],
        },
        {
            "code": "CHG_EMERGENCY", "short_name": "EMERG", "name": "EMERGENCY / STAT CHARGES", "category": "Service Charges", "panel_type": "CHARGE",
            "price": 150.0, "show_unit_column": 0, "sort_order": 901, "parameters": [],
        },
        {
            "code": "CHG_NEEDLE", "short_name": "SYRINGE", "name": "DISPOSABLE NEEDLE & SYRINGE CHARGES", "category": "Service Charges", "panel_type": "CHARGE",
            "price": 30.0, "show_unit_column": 0, "sort_order": 902, "parameters": [],
        },
        {
            "code": "CHG_ECG", "short_name": "ECG", "name": "ECG CHARGES", "category": "Service Charges", "panel_type": "CHARGE",
            "price": 250.0, "show_unit_column": 0, "sort_order": 903, "parameters": [],
        },
    ]
    return panels
