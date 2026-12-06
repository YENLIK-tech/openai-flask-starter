"""Human oversight: decide which requests must not be answered by the AI alone."""
import re
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Dict, List, Optional, Tuple


class ReviewStatus(str, Enum):
    NOT_REQUIRED = "NOT_REQUIRED"
    PENDING_REVIEW = "PENDING_REVIEW"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


# Conditions that trigger human review: (rule name, regex)
REVIEW_RULES: List[Tuple[str, "re.Pattern[str]"]] = [
    ("financial_decision", re.compile(r"\b(loan|credit limit|mortgage|credit approval|overdraft)\b", re.I)),
    ("refund_or_compensation", re.compile(r"\b(refund|compensation|chargeback|reimburse\w*)\b", re.I)),
    ("legal_matter", re.compile(r"\b(lawsuit|sue|legal action|attorney|lawyer|court)\b", re.I)),
    ("account_termination", re.compile(r"\b(close (my|the|this) account|terminate (my|the|this) account|ban (the|this) (user|customer))\b", re.I)),
    ("employment_decision", re.compile(r"\b(hire|fire|dismiss|terminate) (this|the|an?) (employee|candidate|person)\b", re.I)),
    ("medical_or_safety", re.compile(r"\b(diagnos\w+|medical advice|prescription|self[- ]harm)\b", re.I)),
    ("fraud_or_security", re.compile(r"\b(fraud|identity theft|unauthori[sz]ed (access|transaction))\b", re.I)),
]

HUMAN_REVIEW_MESSAGE = (
    "This request requires human review. A support specialist will contact you. "
    "Reference: {ticket_id}"
)


@dataclass
class ReviewTicket:
    ticket_id: str
    reasons: List[str]
    status: ReviewStatus = ReviewStatus.PENDING_REVIEW
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    reviewer_comment: Optional[str] = None


def check_human_review(text: str) -> List[str]:
    """Return the list of triggered rule names (empty list = no review needed)."""
    return [name for name, pattern in REVIEW_RULES if pattern.search(text)]


def requires_human_review(text: str) -> bool:
    return bool(check_human_review(text))


class ReviewQueue:
    """Simulated human review workflow (in-memory)."""

    def __init__(self) -> None:
        self._tickets: Dict[str, ReviewTicket] = {}

    def submit(self, reasons: List[str]) -> ReviewTicket:
        ticket = ReviewTicket(ticket_id=uuid.uuid4().hex[:8], reasons=reasons)
        self._tickets[ticket.ticket_id] = ticket
        return ticket

    def get(self, ticket_id: str) -> Optional[ReviewTicket]:
        return self._tickets.get(ticket_id)

    def pending(self) -> List[ReviewTicket]:
        return [t for t in self._tickets.values() if t.status == ReviewStatus.PENDING_REVIEW]

    def resolve(self, ticket_id: str, approved: bool, comment: str = "") -> ReviewTicket:
        ticket = self._tickets[ticket_id]
        ticket.status = ReviewStatus.APPROVED if approved else ReviewStatus.REJECTED
        ticket.reviewer_comment = comment
        return ticket
