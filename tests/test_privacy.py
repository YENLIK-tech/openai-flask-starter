from app.privacy import detect_pii, mask_pii


def test_email_masked():
    out, found = mask_pii("Write to john@example.com please")
    assert out == "Write to [EMAIL] please"
    assert found == {"EMAIL": 1}


def test_phone_masked():
    out, found = mask_pii("Call +123456789 now")
    assert out == "Call [PHONE] now"
    assert found == {"PHONE": 1}


def test_lab_example():
    out, found = mask_pii("My name is John. Contact me at john@example.com or +123456789.")
    assert out == "My name is John. Contact me at [EMAIL] or [PHONE]."
    assert found == {"EMAIL": 1, "PHONE": 1}


def test_formatted_phone_numbers():
    for phone in ["+7 (701) 123-45-67", "(555) 123-4567", "555-123-4567", "+1 555 123 4567"]:
        out, found = mask_pii(f"Phone: {phone}")
        assert out == "Phone: [PHONE]", phone
        assert found["PHONE"] == 1


def test_multiple_items():
    out, found = mask_pii("a@b.com, c@d.org and +123456789, +987654321")
    assert "@" not in out and "[PHONE]" in out
    assert found == {"EMAIL": 2, "PHONE": 2}


def test_no_false_positives():
    text = "My order 12345 was placed in 2024 and costs 99 dollars."
    out, found = mask_pii(text)
    assert out == text and found == {}


def test_detect_pii():
    assert detect_pii("x@y.io") == {"EMAIL": 1}
    assert detect_pii("hello") == {}


def test_assistant_never_sends_pii_to_model(monkeypatch, tmp_path):
    from app import llm_client
    from app.assistant import SupportAssistant
    from app.audit_logger import AuditLogger
    seen = []
    monkeypatch.setattr(llm_client, "generate", lambda p: seen.append(p) or "ok")
    bot = SupportAssistant(AuditLogger(str(tmp_path / "a.log")))
    bot.handle_message("Contact john@example.com or +123456789")
    assert seen and "john@example.com" not in seen[0] and "123456789" not in seen[0]
    assert "[EMAIL]" in seen[0] and "[PHONE]" in seen[0]
