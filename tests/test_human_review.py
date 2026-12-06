import pytest
from app.assistant import SupportAssistant
from app.audit_logger import AuditLogger
from app.human_review import (ReviewQueue, ReviewStatus, check_human_review,
                              requires_human_review)


@pytest.mark.parametrize("text", [
    "Should this customer receive a loan?",
    "I want a refund for my order",
    "I will sue your company",
    "Please close my account",
    "I suspect fraud on my card",
    "Should we fire this employee?",
])
def test_sensitive_requests_need_review(text):
    assert requires_human_review(text)
    assert check_human_review(text)


@pytest.mark.parametrize("text", ["What are your opening hours?", "How do I reset my password?"])
def test_regular_requests_not_flagged(text):
    assert not requires_human_review(text)


def test_assistant_returns_pending_review(tmp_path):
    bot = SupportAssistant(AuditLogger(str(tmp_path / "a.log")))
    r = bot.handle_message("Should this customer receive a loan?")
    assert r.status == ReviewStatus.PENDING_REVIEW
    assert "requires human review" in r.response
    assert r.ticket_id and bot.queue.get(r.ticket_id).status == ReviewStatus.PENDING_REVIEW


def test_no_ai_answer_for_review_requests(monkeypatch, tmp_path):
    from app import llm_client
    called = []
    monkeypatch.setattr(llm_client, "generate", lambda p: called.append(p) or "x")
    SupportAssistant(AuditLogger(str(tmp_path / "a.log"))).handle_message("Approve this loan")
    assert called == []


def test_review_queue_workflow():
    q = ReviewQueue()
    t = q.submit(["financial_decision"])
    assert t.status == ReviewStatus.PENDING_REVIEW and q.pending() == [t]
    q.resolve(t.ticket_id, approved=False, comment="declined by specialist")
    assert q.get(t.ticket_id).status == ReviewStatus.REJECTED and q.pending() == []
