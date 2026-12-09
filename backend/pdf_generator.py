"""Generate clean A4 clinical PDF reports matching the demo report format using ReportLab."""

from __future__ import annotations

import io
from collections import defaultdict
from typing import Any, Dict, List

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from backend.logic import encode_code128b_widths


def _draw_barcode(c: canvas.Canvas, text: str, x: float, y: float, height: float = 10 * mm, bar_w: float = 1.15) -> None:
    widths = encode_code128b_widths(text)
    cur_x = x
    c.setFillColor(colors.black)
    for idx, w in enumerate(widths):
        pw = w * bar_w
        if idx % 2 == 0:
            c.rect(cur_x, y, pw, height, stroke=0, fill=1)
        cur_x += pw


def _wrap_text(c: canvas.Canvas, text: str, max_width: float, font_name: str, font_size: float) -> List[str]:
    words = text.split()
    lines: List[str] = []
    current = ""
    for word in words:
        trial = f"{current} {word}".strip()
        if c.stringWidth(trial, font_name, font_size) <= max_width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines or [""]


def generate_report_pdf(report: Dict[str, Any], settings: Dict[str, Any]) -> bytes:
    """Render full dynamic multi-page A4 PDF bytes for a patient report."""
    buf = io.BytesIO()
    page_w, page_h = A4
    left_m = 16 * mm
    right_m = page_w - 16 * mm
    content_w = right_m - left_m

    c = canvas.Canvas(buf, pagesize=A4)
    c.setTitle(f"Lab Report - {report['lab_no']} - {report['patient_name']}")

    # Filter out pure billing CHARGE items from clinical lab report; group remaining by page_group
    groups_map: Dict[int, List[Dict[str, Any]]] = defaultdict(list)
    for p in report.get("panels", []):
        ptype = (p.get("panel_type") or p.get("panel_type_snapshot") or "STANDARD").upper()
        if ptype == "CHARGE":
            continue
        pg = int(p.get("page_group") or 1)
        groups_map[pg].append(p)

    sorted_groups = [groups_map[k] for k in sorted(groups_map.keys())] or [[]]

    use_gap = bool(settings.get("use_letterhead_gap", 1))
    top_gap_mm = float(settings.get("letterhead_top_mm", 30.0)) if use_gap else 12.0
    show_header = bool(settings.get("show_lab_header", 0))
    show_barcode = bool(settings.get("show_barcode", 1))
    show_signatures = bool(settings.get("show_signatures", 0))

    def draw_page_header_and_footer(panels_on_page: List[Dict[str, Any]]) -> float:
        y = page_h - (top_gap_mm * mm)

        if show_header:
            c.setFont("Times-Bold", 15)
            c.drawCentredString(page_w / 2, y + 14 * mm, settings.get("lab_name", "DIAGNOSTIC LABORATORY"))
            c.setFont("Times-Roman", 9)
            tagline = settings.get("tagline", "")
            if tagline:
                c.drawCentredString(page_w / 2, y + 9.5 * mm, tagline)
            addr_line = " | ".join(x for x in [settings.get("address", ""), settings.get("phone", "")] if x)
            if addr_line:
                c.drawCentredString(page_w / 2, y + 5.5 * mm, addr_line)

        # Patient header block (matches demo PDF)
        c.setLineWidth(1.0)
        c.setStrokeColor(colors.black)
        c.line(left_m, y, right_m, y)

        row_y = y - 5.5 * mm
        c.setFont("Times-Roman", 9.5)

        age_val = report.get("age_value", "")
        if isinstance(age_val, float) and age_val.is_integer():
            age_disp = str(int(age_val))
        else:
            age_disp = str(age_val)
        age_sex = f"{age_disp} {report.get('age_unit', 'YEAR')}   / {report.get('sex', 'M')}"

        page_rep_date = (
            (panels_on_page[0].get("reported_at") if panels_on_page else "")
            or report.get("reported_date", "")
        )

        # Left column
        lbl_x = left_m + 1 * mm
        val_x = left_m + 31 * mm
        c.drawString(lbl_x, row_y, "Pat' Name")
        c.drawString(val_x - 3 * mm, row_y, ":")
        c.drawString(val_x, row_y, str(report.get("patient_name", "")).upper())

        c.drawString(lbl_x, row_y - 6 * mm, "Age/Sex")
        c.drawString(val_x - 3 * mm, row_y - 6 * mm, ":")
        c.drawString(val_x, row_y - 6 * mm, age_sex)

        c.drawString(lbl_x, row_y - 12 * mm, "Ref. by Dr.")
        c.drawString(val_x - 3 * mm, row_y - 12 * mm, ":")
        c.drawString(val_x, row_y - 12 * mm, str(report.get("ref_doctor", "")).upper())

        # Right column
        r_lbl_x = left_m + 108 * mm
        r_val_x = left_m + 140 * mm
        c.drawString(r_lbl_x, row_y, "Lab No.")
        c.drawString(r_val_x - 3 * mm, row_y, ":")
        c.drawString(r_val_x, row_y, str(report.get("lab_no", "")))

        c.drawString(r_lbl_x, row_y - 6 * mm, "Collection Date")
        c.drawString(r_val_x - 3 * mm, row_y - 6 * mm, ":")
        c.drawString(r_val_x, row_y - 6 * mm, str(report.get("collection_date", "")))

        c.drawString(r_lbl_x, row_y - 12 * mm, "Reported Date")
        c.drawString(r_val_x - 3 * mm, row_y - 12 * mm, ":")
        c.drawString(r_val_x, row_y - 12 * mm, str(page_rep_date))

        bottom_header_y = row_y - 15 * mm
        c.line(left_m, bottom_header_y, right_m, bottom_header_y)

        # Footer: thick line + barcode + optional signatures
        footer_line_y = 48 * mm
        if show_signatures:
            c.setFont("Times-Roman", 9)
            c.drawString(left_m + 2 * mm, footer_line_y + 5 * mm, settings.get("technician_name", "Lab Technician"))
            c.drawRightString(
                right_m - 2 * mm,
                footer_line_y + 5 * mm,
                f"{settings.get('pathologist_name', '')} ({settings.get('pathologist_qual', '')})".strip(" ()"),
            )

        c.setLineWidth(1.4)
        c.line(left_m, footer_line_y, right_m, footer_line_y)
        c.setLineWidth(0.8)

        if show_barcode:
            _draw_barcode(c, str(report.get("lab_no", "0")), left_m + 2 * mm, footer_line_y - 13 * mm, height=9.5 * mm)

        return bottom_header_y - 5.5 * mm

    for page_idx, panels in enumerate(sorted_groups):
        if page_idx > 0:
            c.showPage()
        y = draw_page_header_and_footer(panels)

        for p_idx, panel in enumerate(panels):
            if y < 65 * mm:
                c.showPage()
                y = draw_page_header_and_footer(panels[p_idx:])

            # Underlined Panel Title
            title = str(panel.get("panel_name_snapshot", "")).upper()
            c.setFont("Times-Roman", 10.5)
            title_w = c.stringWidth(title, "Times-Roman", 10.5)
            c.drawCentredString(page_w / 2, y, title)
            c.setLineWidth(0.7)
            c.line((page_w - title_w) / 2, y - 1.5, (page_w + title_w) / 2, y - 1.5)
            y -= 7 * mm

            col_param = left_m + 1 * mm
            col_colon = left_m + 66 * mm
            col_res = left_m + 69 * mm
            col_unit = left_m + 91 * mm
            col_norm = left_m + 128 * mm

            ptype = (panel.get("panel_type") or panel.get("panel_type_snapshot") or "STANDARD").upper()

            if ptype == "CULTURE":
                cdata = panel.get("culture_data") or {}
                meta_rows = [
                    ("Specimen", cdata.get("specimen") or panel.get("specimen") or ""),
                    ("Method", panel.get("method") or "Aerobic Culture & Sensitivity"),
                    ("Gram Stain / Smear", cdata.get("gram_stain") or ""),
                    ("Colony Count / Growth", cdata.get("colony_count") or ""),
                    ("Organism Isolated", cdata.get("organism") or ""),
                ]
                for lbl, val in meta_rows:
                    if not str(val).strip():
                        continue
                    if y < 56 * mm:
                        c.showPage()
                        y = draw_page_header_and_footer([panel])
                    c.setFont("Times-Roman", 9.5)
                    c.drawString(col_param, y, lbl)
                    c.drawString(col_colon - 10 * mm, y, ":")
                    c.setFont("Times-Bold" if lbl == "Organism Isolated" else "Times-Roman", 9.5)
                    for line in _wrap_text(c, str(val), content_w - 60 * mm, "Times-Bold" if lbl == "Organism Isolated" else "Times-Roman", 9.5):
                        c.drawString(col_colon - 6 * mm, y, line)
                        y -= 5.2 * mm
                    y -= 0.8 * mm

                antibiotics = cdata.get("antibiotics") or []
                if antibiotics:
                    y -= 2 * mm
                    if y < 60 * mm:
                        c.showPage()
                        y = draw_page_header_and_footer([panel])
                    c.setFont("Times-Bold", 9.5)
                    c.drawString(col_param, y, "ANTIBIOTIC SENSITIVITY PATTERN:")
                    y -= 5.5 * mm
                    c.setFont("Times-Bold", 9)
                    c.drawString(col_param, y, "Antibiotic")
                    c.drawString(left_m + 95 * mm, y, "Sensitivity")
                    c.drawString(left_m + 135 * mm, y, "MIC / Note")
                    y -= 2 * mm
                    c.setLineWidth(0.5)
                    c.line(col_param, y, right_m, y)
                    y -= 4.5 * mm
                    for ab in antibiotics:
                        if not ab.get("name"):
                            continue
                        if y < 56 * mm:
                            c.showPage()
                            y = draw_page_header_and_footer([panel])
                        sens = str(ab.get("sensitivity") or "S").upper()
                        sens_label = {"S": "SENSITIVE (S)", "I": "INTERMEDIATE (I)", "R": "RESISTANT (R)"}.get(sens, sens)
                        c.setFont("Times-Roman", 9.2)
                        c.drawString(col_param, y, str(ab.get("name", "")))
                        c.setFont("Times-Bold" if sens == "S" else "Times-Roman", 9.2)
                        c.drawString(left_m + 95 * mm, y, sens_label)
                        c.setFont("Times-Roman", 9)
                        c.drawString(left_m + 135 * mm, y, str(ab.get("mic") or ""))
                        y -= 5.2 * mm
                if cdata.get("growth_notes"):
                    y -= 2 * mm
                    c.setFont("Times-Roman", 9)
                    for wline in _wrap_text(c, f"Note: {cdata['growth_notes']}", content_w - 4 * mm, "Times-Roman", 9):
                        c.drawString(col_param, y, wline)
                        y -= 4.2 * mm

            elif ptype in ("HISTOPATHOLOGY", "NARRATIVE"):
                ndata = panel.get("narrative_data") or {}
                sections = [
                    ("Specimen Received", ndata.get("specimen") or panel.get("specimen") or ""),
                    ("Clinical History", ndata.get("clinical_history") or ""),
                    ("Gross Examination", ndata.get("gross") or ""),
                    ("Microscopic Examination", ndata.get("microscopic") or ""),
                    ("IMPRESSION / DIAGNOSIS", ndata.get("impression") or panel.get("interpretation") or ""),
                    ("Advice / Notes", ndata.get("notes") or ""),
                ]
                for heading, body in sections:
                    if not str(body).strip():
                        continue
                    if y < 60 * mm:
                        c.showPage()
                        y = draw_page_header_and_footer([panel])
                    is_imp = heading.startswith("IMPRESSION")
                    c.setFont("Times-Bold", 9.8 if is_imp else 9.5)
                    c.drawString(col_param, y, f"{heading}:")
                    y -= 4.8 * mm
                    font_use = "Times-Bold" if is_imp else "Times-Roman"
                    c.setFont(font_use, 9.5)
                    for raw_line in str(body).splitlines():
                        for wline in _wrap_text(c, raw_line.strip(), content_w - 6 * mm, font_use, 9.5):
                            if y < 56 * mm:
                                c.showPage()
                                y = draw_page_header_and_footer([panel])
                                c.setFont(font_use, 9.5)
                            c.drawString(col_param + 2 * mm, y, wline)
                            y -= 4.6 * mm
                    y -= 2.5 * mm

            else:
                show_unit = bool(panel.get("show_unit_column", 1))

                # Table header
                c.setFont("Times-Roman", 9.5)
                c.drawString(col_param, y, "PARAMETER")
                c.drawString(col_res, y, "RESULT")
                if show_unit:
                    c.drawString(col_unit, y, "UNIT")
                c.drawString(col_norm, y, "NORMAL RANGE")
                y -= 5 * mm

                # Specimen / Method line if present
                specimen = (panel.get("specimen") or "").strip()
                method = (panel.get("method") or "").strip()
                if specimen or method:
                    c.setFont("Times-Roman", 9.5)
                    spec_lbl = f"Specimen :{specimen}, Method" if specimen else "Method"
                    c.drawString(col_param, y, spec_lbl)
                    c.drawString(col_colon, y, ":")
                    c.drawString(col_res, y, method)
                    y -= 6.5 * mm

                last_group = ""
                for res in panel.get("results", []):
                    if y < 56 * mm:
                        c.showPage()
                        y = draw_page_header_and_footer([panel])

                    grp = (res.get("group_header") or "").strip()
                    if grp and grp != last_group:
                        if last_group == "":
                            y -= 2 * mm
                        c.setFont("Times-Roman", 9.5)
                        c.drawString(col_param, y, grp)
                        y -= 6 * mm
                        last_group = grp

                    c.setFont("Times-Roman", 9.5)
                    c.drawString(col_param, y, str(res.get("parameter_name", "")))
                    c.drawString(col_colon, y, ":")

                    val_str = str(res.get("result_value", "") or "")
                    is_abn = bool(res.get("is_abnormal", 0))
                    c.setFont("Times-Bold" if is_abn else "Times-Roman", 9.5)
                    c.drawString(col_res, y, val_str)

                    c.setFont("Times-Roman", 9.5)
                    if show_unit and res.get("unit"):
                        c.drawString(col_unit, y, str(res.get("unit", "")))
                    if res.get("normal_range_text"):
                        c.drawString(col_norm, y, str(res.get("normal_range_text", "")))
                    y -= 6.2 * mm

                # Interpretation
                interp = (panel.get("interpretation") or "").strip()
                if interp:
                    y -= 1 * mm
                    c.setFont("Times-Roman", 9.5)
                    c.drawString(col_param, y, "Interpretation")
                    c.drawString(col_colon, y, ":")
                    c.drawString(col_res, y, interp)
                    y -= 6.5 * mm

            # Comments
            comments = (panel.get("comments") or "").strip()
            if comments:
                y -= 1 * mm
                c.setFont("Times-Roman", 8.8)
                c.drawString(col_param, y, "Comments:")
                y -= 5 * mm
                c.setFont("Times-Roman", 8.2)
                for line in comments.splitlines():
                    for wrapped in _wrap_text(c, line.strip(), content_w - 4 * mm, "Times-Roman", 8.2):
                        if y < 56 * mm:
                            c.showPage()
                            y = draw_page_header_and_footer([panel])
                        c.drawString(col_param, y, wrapped)
                        y -= 3.8 * mm
                y -= 1.5 * mm

            # End of report marker
            eor = (panel.get("end_of_report_text") or "").strip()
            if eor:
                c.setFont("Times-Roman", 8.5)
                c.drawString(col_param, y, eor)
                y -= 6 * mm

            y -= 4 * mm

    c.save()
    return buf.getvalue()
