"""Audit logging of AI-related events (JSON Lines). Secrets are redacted, raw user text is never stored."""
import json
import re
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

# Required event types
USER_REQUEST_RECEIVED = "USER_REQUEST_RECEIVED"
PII_DETECTED_AND_MASKED = "PII_DETECTED_AND_MASKED"
HUMAN_REVIEW_REQUESTED = "HUMAN_REVIEW_REQUESTED"
AI_RESPONSE_GENERATED = "AI_RESPONSE_GENERATED"
GOVERNANCE_CONTROL_TRIGGERED = "GOVERNANCE_CONTROL_TRIGGERED"

EVENT_TYPES = {
    USER_REQUEST_RECEIVED,
    PII_DETECTED_AND_MASKED,
    HUMAN_REVIEW_REQUESTED,
    AI_RESPONSE_GENERATED,
    GOVERNANCE_CONTROL_TRIGGERED,
}

SENSITIVE_KEYS = re.compile(r"(password|passwd|secret|token|api[_-]?key|authorization|credential)", re.I)
SECRET_VALUE_PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9_-]{8,}"),
    re.compile(r"Bearer\s+[A-Za-z0-9._-]+", re.I),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
]
REDACTED = "[REDACTED]"


def _sanitize(value: Any, key: Optional[str] = None) -> Any:
    if key and SENSITIVE_KEYS.search(key):
        return REDACTED
    if isinstance(value, dict):
        return {k: _sanitize(v, k) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_sanitize(v) for v in value]
    if isinstance(value, str):
        for pattern in SECRET_VALUE_PATTERNS:
            value = pattern.sub(REDACTED, value)
    return value


class AuditLogger:
    def __init__(self, log_file: str = "logs/audit.log") -> None:
        self.log_file = Path(log_file)
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

    def log_event(self, event_type: str, details: Optional[Dict[str, Any]] = None,
                  request_id: Optional[str] = None) -> Dict[str, Any]:
        if event_type not in EVENT_TYPES:
            raise ValueError(f"Unknown audit event type: {event_type}")
        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event_type": event_type,
            "request_id": request_id,
            "details": _sanitize(details or {}),
        }
        with self._lock, self.log_file.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        return record

    def read_events(self) -> List[Dict[str, Any]]:
        if not self.log_file.exists():
            return []
        with self.log_file.open(encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]
