"""Customer support assistant with governance controls applied in a fixed pipeline:
receive -> injection guard -> human-review check -> PII masking -> AI -> audit."""
import hashlib
import re
import uuid
from dataclasses import dataclass
from typing import List, Optional

from app import llm_client
from app.audit_logger import (AI_RESPONSE_GENERATED, GOVERNANCE_CONTROL_TRIGGERED,
                              HUMAN_REVIEW_REQUESTED, PII_DETECTED_AND_MASKED,
                              USER_REQUEST_RECEIVED, AuditLogger)
from app.human_review import (HUMAN_REVIEW_MESSAGE, ReviewQueue, ReviewStatus,
                              check_human_review)
from app.privacy import mask_pii

AI_DISCLOSURE = "[AI-generated response] "
INJECTION_PATTERNS = [
    re.compile(r"ignore (all |any )?(previous|prior|above) (instructions|rules)", re.I),
    re.compile(r"(reveal|show|print) (your )?(system prompt|hidden instructions)", re.I),
    re.compile(r"disregard (your|the) (rules|guidelines|instructions)", re.I),
]
INJECTION_MESSAGE = "Your request was blocked by a security policy. Please rephrase your question."


@dataclass
class AssistantResult:
    request_id: str
    response: str
    status: ReviewStatus
    ticket_id: Optional[str] = None
    pii_found: Optional[dict] = None
    blocked: bool = False


class SupportAssistant:
    def __init__(self, audit_logger: Optional[AuditLogger] = None,
                 review_queue: Optional[ReviewQueue] = None) -> None:
        self.audit = audit_logger or AuditLogger()
        self.queue = review_queue or ReviewQueue()

    def handle_message(self, message: str) -> AssistantResult:
        rid = uuid.uuid4().hex[:8]
        # Raw text is never logged: only its length and a short hash.
        self.audit.log_event(USER_REQUEST_RECEIVED, {
            "length": len(message),
            "sha256_prefix": hashlib.sha256(message.encode()).hexdigest()[:12],
        }, rid)

        if any(p.search(message) for p in INJECTION_PATTERNS):
            self.audit.log_event(GOVERNANCE_CONTROL_TRIGGERED,
                                 {"control": "prompt_injection_guard"}, rid)
            return AssistantResult(rid, INJECTION_MESSAGE, ReviewStatus.NOT_REQUIRED, blocked=True)

        reasons: List[str] = check_human_review(message)
        if reasons:
            ticket = self.queue.submit(reasons)
            self.audit.log_event(HUMAN_REVIEW_REQUESTED,
                                 {"ticket_id": ticket.ticket_id, "reasons": reasons,
                                  "status": ticket.status.value}, rid)
            self.audit.log_event(GOVERNANCE_CONTROL_TRIGGERED,
                                 {"control": "human_oversight", "reasons": reasons}, rid)
            return AssistantResult(rid, HUMAN_REVIEW_MESSAGE.format(ticket_id=ticket.ticket_id),
                                   ticket.status, ticket_id=ticket.ticket_id)

        masked, found = mask_pii(message)
        if found:
            self.audit.log_event(PII_DETECTED_AND_MASKED, {"pii_types": found}, rid)
            self.audit.log_event(GOVERNANCE_CONTROL_TRIGGERED,
                                 {"control": "pii_masking", "pii_types": found}, rid)

        answer = llm_client.generate(masked)  # model only ever receives masked text
        self.audit.log_event(AI_RESPONSE_GENERATED,
                             {"response_length": len(answer), "pii_masked": bool(found)}, rid)
        return AssistantResult(rid, AI_DISCLOSURE + answer, ReviewStatus.NOT_REQUIRED,
                               pii_found=found or None)
