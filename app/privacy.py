"""PII protection: detect and mask e-mails and phone numbers before the AI model sees them."""
import re
from typing import Dict, Tuple

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
# Candidate phone: optional +, digits separated by spaces, dots, dashes or parentheses.
PHONE_CANDIDATE_RE = re.compile(r"(?<![\w])(?:\+?\d|\()[\d\s().-]{6,}\d(?![\w])")

MIN_PHONE_DIGITS = 9
MAX_PHONE_DIGITS = 15


def _is_phone(candidate: str) -> bool:
    digits = re.sub(r"\D", "", candidate)
    return MIN_PHONE_DIGITS <= len(digits) <= MAX_PHONE_DIGITS


def detect_pii(text: str) -> Dict[str, int]:
    """Return counts of detected PII by type, e.g. {'EMAIL': 1, 'PHONE': 2}."""
    _, found = mask_pii(text)
    return found


def mask_pii(text: str) -> Tuple[str, Dict[str, int]]:
    """Mask e-mails and phone numbers. Returns (masked_text, {type: count})."""
    found: Dict[str, int] = {}

    masked, n = EMAIL_RE.subn("[EMAIL]", text)
    if n:
        found["EMAIL"] = n

    phone_count = 0

    def _phone_sub(match: "re.Match[str]") -> str:
        nonlocal phone_count
        if _is_phone(match.group(0)):
            phone_count += 1
            return "[PHONE]"
        return match.group(0)

    masked = PHONE_CANDIDATE_RE.sub(_phone_sub, masked)
    if phone_count:
        found["PHONE"] = phone_count
    return masked, found
