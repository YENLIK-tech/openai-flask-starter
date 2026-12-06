# AI Governance Policy — Customer Support Assistant

Version 1.0 · Aligned with NIST AI RMF and ISO/IEC 42001 principles (not a formal certification).

## 1. Purpose and Scope
The assistant answers routine customer support questions (opening hours, order status, how-to). It is
intended for use by customers and support staff in the corporate environment. It must **not** make
decisions on loans, credit, refunds, legal matters, account termination, employment, medical or
security/fraud issues. Scope covers the code in `app/`, its audit logs, and the review queue.

## 2. Data Protection
- E-mail addresses and phone numbers are detected and replaced with `[EMAIL]` and `[PHONE]` in
  `app/privacy.py` **before** any text is sent to the AI model.
- The AI model never receives the original PII.
- Raw user messages are not written to logs; only length, a short hash, and PII type counts.
- Passwords, API keys and tokens are never logged (automatic redaction). Secrets are kept in
  environment variables, not in the repository.
- Only data necessary for support is processed (data minimisation).

## 3. Human Oversight
Requests matching rules in `app/human_review.py` are **not** answered by the AI. They receive the
message "This request requires human review", a ticket is created with status `PENDING_REVIEW`, and a
support specialist decides (`APPROVED` / `REJECTED`). Triggers: financial decisions (loan, credit,
mortgage), refunds/compensation, legal matters, account termination, employment decisions,
medical/safety topics, fraud/security incidents. The rule list is reviewed quarterly.

## 4. Transparency
Every AI-generated answer starts with "[AI-generated response]". Users are told when a request is
escalated to a human. Users may ask for a human agent at any time.

## 5. Audit Logging
Events recorded to `logs/audit.log` (JSON Lines, UTC timestamp, event type, request id):
`USER_REQUEST_RECEIVED`, `PII_DETECTED_AND_MASKED`, `HUMAN_REVIEW_REQUESTED`,
`AI_RESPONSE_GENERATED`, `GOVERNANCE_CONTROL_TRIGGERED` (PII masking, human oversight, prompt-injection
block). Logs are access-restricted and retained for a period defined by the company retention policy.

## 6. Incident Reporting
Any governance or security issue (PII leak, wrong decision by AI, prompt-injection bypass, secret
exposure) must be reported immediately to the AI Governance Officer at
`ai-governance@company.example` or via a GitHub issue labelled `governance-incident` (without including
personal data). The report should contain: date/time, request id from the audit log, description, and
impact. The incident is triaged within 1 business day, mitigated, documented in the risk register, and
a regression test is added.
