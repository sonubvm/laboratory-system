"""Protocol parsers for HL7 v2.x, ASTM E1381/E1394, and Key-Value / CSV analyzer streams."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional


MLLP_START = b"\x0b"
MLLP_END = b"\x1c\x0d"

ASTM_ENQ = 0x05
ASTM_ACK = 0x06
ASTM_NAK = 0x15
ASTM_EOT = 0x04
ASTM_STX = 0x02
ASTM_ETX = 0x03
ASTM_ETB = 0x17


@dataclass
class ParsedAnalyzerReport:
    protocol: str
    sample_id: str
    patient_name: str = ""
    results: Dict[str, str] = field(default_factory=dict)
    units: Dict[str, str] = field(default_factory=dict)
    message_control_id: str = "1"
    raw_text: str = ""


def _clean_hl7_code(field_val: str) -> List[str]:
    """Return candidate codes from HL7 CE field like 'HGB^Haemoglobin^LN' or '6690-2^WBC^LN'."""
    parts = [p.strip() for p in (field_val or "").split("^") if p.strip()]
    candidates: List[str] = []
    for p in parts:
        candidates.append(p)
        if "-" in p:
            candidates.append(p.split("-")[0])
    return candidates


def parse_hl7_message(raw: str) -> ParsedAnalyzerReport:
    """Parse an HL7 v2.x ORU^R01 message into sample_id and test results."""
    cleaned = raw.strip("\x0b\x1c\r\n ")
    lines = [ln.strip() for ln in re.split(r"[\r\n]+", cleaned) if ln.strip()]
    sample_id = ""
    patient_name = ""
    msg_ctrl_id = "1"
    results: Dict[str, str] = {}
    units: Dict[str, str] = {}

    for line in lines:
        fields = line.split("|")
        seg = fields[0].strip().upper()
        if seg == "MSH" and len(fields) > 9:
            msg_ctrl_id = fields[9].strip() or "1"
        elif seg == "PID":
            if len(fields) > 3 and not sample_id:
                sample_id = fields[3].split("^")[0].strip()
            if len(fields) > 5 and not patient_name:
                patient_name = fields[5].replace("^", " ").strip()
        elif seg == "OBR":
            # OBR-3 (Filler Order) or OBR-2 (Placer Order) commonly holds Sample ID / Lab No
            cand3 = fields[3].split("^")[0].strip() if len(fields) > 3 else ""
            cand2 = fields[2].split("^")[0].strip() if len(fields) > 2 else ""
            if cand3:
                sample_id = cand3
            elif cand2 and not sample_id:
                sample_id = cand2
        elif seg == "SPM" and len(fields) > 2 and not sample_id:
            sample_id = fields[2].split("^")[0].strip()
        elif seg == "OBX" and len(fields) > 5:
            code_field = fields[3]
            val = fields[5].strip()
            unit = fields[6].split("^")[0].strip() if len(fields) > 6 else ""
            candidates = _clean_hl7_code(code_field)
            if candidates and val != "":
                primary = candidates[0]
                # Store primary and secondary alias if first looks like LOINC numeric
                results[primary] = val
                if unit:
                    units[primary] = unit
                if len(candidates) > 1 and any(c.isalpha() for c in candidates[1]):
                    alt = candidates[1]
                    results.setdefault(alt, val)
                    if unit:
                        units.setdefault(alt, unit)

    return ParsedAnalyzerReport(
        protocol="HL7",
        sample_id=sample_id,
        patient_name=patient_name,
        results=results,
        units=units,
        message_control_id=msg_ctrl_id,
        raw_text=cleaned,
    )


def build_hl7_ack(msg_control_id: str = "1") -> bytes:
    """Build MLLP-framed HL7 ACK message."""
    ack = (
        f"MSH|^~\\&|LIS|LAB|ANALYZER|LAB||ACK^R01|{msg_control_id}|P|2.3.1\r"
        f"MSA|AA|{msg_control_id}\r"
    )
    return MLLP_START + ack.encode("utf-8") + MLLP_END


def strip_astm_framing(raw_bytes: bytes) -> str:
    """Strip ASTM STX/ETX/ETB/checksum/frame-numbers into clean record lines."""
    text = raw_bytes.decode("latin-1", errors="replace")
    # Remove STX + optional frame digit, and ETX/ETB + 2-char checksum
    text = re.sub(r"\x02\d?", "", text)
    text = re.sub(r"[\x03\x17][0-9A-Fa-f]{0,2}", "", text)
    text = text.replace("\x05", "").replace("\x04", "").replace("\x06", "")
    lines = []
    for ln in re.split(r"[\r\n]+", text):
        s = ln.strip()
        if not s:
            continue
        # Strip leading single frame digit before H|, P|, O|, R|, L|, C|
        s = re.sub(r"^[0-7]([HPORLC]\|)", r"\1", s)
        lines.append(s)
    return "\n".join(lines)


def parse_astm_message(raw: str) -> ParsedAnalyzerReport:
    """Parse ASTM E1394 records (H, P, O, R, L) into sample_id and test results."""
    lines = [ln.strip() for ln in re.split(r"[\r\n]+", raw) if ln.strip()]
    sample_id = ""
    patient_name = ""
    results: Dict[str, str] = {}
    units: Dict[str, str] = {}

    for line in lines:
        line = re.sub(r"^[0-7]([HPORLC]\|)", r"\1", line)
        fields = line.split("|")
        rec = fields[0].strip().upper()
        if rec == "P":
            if len(fields) > 5 and not patient_name:
                patient_name = fields[5].replace("^", " ").strip()
            if len(fields) > 2 and not sample_id and fields[2].strip():
                sample_id = fields[2].split("^")[0].strip()
        elif rec == "O":
            # O|1|18|... or O|1||18^1^1
            f2 = fields[2].split("^")[0].strip() if len(fields) > 2 else ""
            f3 = fields[3].split("^")[0].strip() if len(fields) > 3 else ""
            if f2:
                sample_id = f2
            elif f3:
                sample_id = f3
        elif rec == "R" and len(fields) > 3:
            # R|1|^^^HGB^1|12.1|gm%||...
            test_field = fields[2]
            parts = [p.strip() for p in test_field.split("^") if p.strip()]
            code = parts[0] if parts else ""
            val = fields[3].strip()
            unit = fields[4].strip() if len(fields) > 4 else ""
            if code and val != "":
                results[code] = val
                if unit:
                    units[code] = unit

    return ParsedAnalyzerReport(
        protocol="ASTM",
        sample_id=sample_id,
        patient_name=patient_name,
        results=results,
        units=units,
        raw_text=raw,
    )


def parse_kv_message(raw: str) -> ParsedAnalyzerReport:
    """Parse simple Key=Value or Key:Value analyzer output like 'ID=18; HGB=12.1; WBC=6900'."""
    sample_id = ""
    results: Dict[str, str] = {}
    tokens = re.split(r"[;\r\n,]+", raw.strip())
    for tok in tokens:
        m = re.match(r"^\s*([A-Za-z0-9_\-%/]+)\s*[:=]\s*(.+?)\s*$", tok)
        if not m:
            continue
        k, v = m.group(1).strip(), m.group(2).strip()
        ku = k.upper()
        if ku in {"ID", "SAMPLE", "SAMPLE_ID", "SID", "LABNO", "LAB_NO"}:
            sample_id = v
        else:
            results[k] = v

    return ParsedAnalyzerReport(
        protocol="KV_SERIAL",
        sample_id=sample_id,
        results=results,
        raw_text=raw,
    )
