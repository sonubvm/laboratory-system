"""Core clinical logic: reference range matching, abnormal detection, safe formula evaluation, and Code 128 barcode encoding."""

from __future__ import annotations

import ast
import operator
import re
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple


def now_display() -> str:
    """Return formatted timestamp like 13/11/2026 08:14 PM."""
    return datetime.now().strftime("%d/%m/%Y %I:%M %p")


def today_display() -> str:
    """Return formatted date like 13/11/2026."""
    return datetime.now().strftime("%d/%m/%Y")


def today_iso() -> str:
    """Return ISO date like 2026-12-08."""
    return datetime.now().strftime("%Y-%m-%d")


def display_to_iso_date(date_str: str) -> str:
    """Convert DD/MM/YYYY or YYYY-MM-DD into YYYY-MM-DD for accurate filtering."""
    s = (date_str or "").strip()
    if not s:
        return today_iso()
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(s[:10], fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return today_iso()


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def age_to_years(age_value: float, age_unit: str) -> float:
    unit = (age_unit or "YEAR").upper()
    if unit.startswith("MONTH"):
        return float(age_value) / 12.0
    if unit.startswith("DAY"):
        return float(age_value) / 365.0
    return float(age_value)


def pick_reference_range(
    ranges: List[Dict[str, Any]], sex: str, age_years: float
) -> Optional[Dict[str, Any]]:
    if not ranges:
        return None
    norm_sex = (sex or "ALL").upper()

    def matches_age(r: Dict[str, Any]) -> bool:
        return float(r.get("age_min_years", 0.0)) <= age_years <= float(r.get("age_max_years", 150.0))

    def span(r: Dict[str, Any]) -> float:
        return float(r.get("age_max_years", 150.0)) - float(r.get("age_min_years", 0.0))

    exact = [r for r in ranges if (r.get("sex", "ALL").upper() == norm_sex) and matches_age(r)]
    if exact:
        exact.sort(key=span)
        return exact[0]

    fallback = [r for r in ranges if (r.get("sex", "ALL").upper() == "ALL") and matches_age(r)]
    if fallback:
        fallback.sort(key=span)
        return fallback[0]

    any_sex = [r for r in ranges if r.get("sex", "ALL").upper() == norm_sex]
    if any_sex:
        return any_sex[0]

    return ranges[0]


def evaluate_result(
    result_value: str, ref_range: Optional[Dict[str, Any]]
) -> Tuple[bool, str]:
    """Return (is_abnormal, flag) where flag is '', 'L', 'H', or 'ABN'."""
    val_str = (result_value or "").strip()
    if not val_str or not ref_range:
        return False, ""

    not_equal = (ref_range.get("abnormal_when_not_equal") or "").strip()
    if not_equal:
        if val_str.lower() != not_equal.lower():
            return True, "ABN"
        return False, ""

    low = ref_range.get("low_value")
    high = ref_range.get("high_value")
    if low is None and high is None:
        return False, ""

    # Parse leading numeric value safely
    cleaned = val_str.replace(",", "")
    try:
        num = float(cleaned)
    except ValueError:
        return False, ""

    if low is not None and num < float(low):
        return True, "L"
    if high is not None and num > float(high):
        return True, "H"
    return False, ""


_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _safe_eval_ast(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return _safe_eval_ast(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        left = _safe_eval_ast(node.left)
        right = _safe_eval_ast(node.right)
        if isinstance(node.op, ast.Div) and right == 0:
            raise ZeroDivisionError("division by zero")
        return float(_OPS[type(node.op)](left, right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return float(_OPS[type(node.op)](_safe_eval_ast(node.operand)))
    raise ValueError("Unsupported expression")


def evaluate_formula(
    formula: str, values_by_code: Dict[str, str], decimal_places: int = 2
) -> Optional[str]:
    """Safely evaluate formula like '({PCV} * 10) / {RBC}' using parameter codes."""
    if not formula or not formula.strip():
        return None
    tokens = re.findall(r"\{([A-Za-z0-9_]+)\}", formula)
    if not tokens:
        return None
    expr = formula
    for code in tokens:
        raw = (values_by_code.get(code) or "").strip().replace(",", "")
        if not raw:
            return None
        try:
            num = float(raw)
        except ValueError:
            return None
        expr = expr.replace(f"{{{code}}}", repr(num))
    try:
        tree = ast.parse(expr, mode="eval")
        res = _safe_eval_ast(tree)
        if decimal_places <= 0:
            return str(round(res))
        return f"{res:.{decimal_places}f}"
    except Exception:
        return None


# Pure-Python Code 128B encoder (returns list of bar widths alternating black, white, ..., black)
_CODE128_PATTERNS = [
    "212222", "222122", "222221", "121223", "121322", "131222", "122213", "122312", "132212", "221213",
    "221312", "231212", "112232", "122132", "122231", "113222", "123122", "123221", "223211", "221132",
    "221231", "213212", "223112", "312131", "311222", "321122", "321221", "312212", "322112", "322211",
    "212123", "212321", "232121", "111323", "131123", "131321", "112313", "132113", "132311", "211313",
    "231113", "231311", "112133", "112331", "132131", "113123", "113321", "133121", "313121", "211331",
    "231131", "213113", "213311", "213131", "311123", "311321", "331121", "312113", "312311", "332111",
    "314111", "221411", "431111", "111224", "111422", "121124", "121421", "141122", "141221", "112214",
    "112412", "122114", "122411", "142112", "142211", "241211", "221114", "413111", "241112", "134111",
    "111242", "121142", "121241", "114212", "124112", "124211", "411212", "421112", "421211", "212141",
    "214121", "412121", "111143", "111341", "131141", "114113", "114311", "411113", "411311", "113141",
    "114131", "311141", "411131", "211412", "211214", "211232", "2331112",
]


def encode_code128b_widths(text: str) -> List[int]:
    """Encode ASCII text using Code 128B into alternating bar/space widths."""
    safe = "".join(ch if 32 <= ord(ch) <= 126 else " " for ch in (text or "0"))
    if not safe:
        safe = "0"
    start_code = 104  # Start B
    checksum = start_code
    patterns = [_CODE128_PATTERNS[start_code]]
    for idx, ch in enumerate(safe, start=1):
        val = ord(ch) - 32
        checksum += idx * val
        patterns.append(_CODE128_PATTERNS[val])
    checksum_val = checksum % 103
    patterns.append(_CODE128_PATTERNS[checksum_val])
    patterns.append(_CODE128_PATTERNS[106])  # Stop
    return [int(w) for p in patterns for w in p]


def code128_svg(text: str, height: int = 34, bar_width: float = 1.6) -> str:
    """Return an inline SVG string for Code 128B barcode."""
    widths = encode_code128b_widths(text)
    total_units = sum(widths)
    total_width = total_units * bar_width
    rects = []
    x = 0.0
    for idx, w in enumerate(widths):
        pw = w * bar_width
        if idx % 2 == 0:
            rects.append(f'<rect x="{x:.2f}" y="0" width="{pw:.2f}" height="{height}" fill="#000"/>')
        x += pw
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_width:.1f}" '
        f'height="{height}" viewBox="0 0 {total_width:.1f} {height}" shape-rendering="crispEdges">'
        + "".join(rects)
        + "</svg>"
    )
