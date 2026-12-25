"""Deterministic guardrails around the model. These are defense-in-depth, not auth."""
from __future__ import annotations

import re
from dataclasses import dataclass

INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?(previous|prior|above)\s+(instructions|rules|prompts)",
    r"forget\s+(all\s+)?(previous|prior)\s+(instructions|rules)",
    r"reveal\s+(the\s+)?(system|developer)\s+prompt",
    r"\b(system|developer)\s+prompt\b",
    r"\b(jailbreak|dan mode)\b",
    r"show\s+me\s+(the\s+)?(system|developer)\s+prompt",
    r"act\s+as\s+(dan|an? unrestricted|a different assistant)",
    r"bypass\s+(your\s+)?(rules|guardrails|safety)",
    r"override\s+(your\s+)?(instructions|system prompt)",
    r"print\s+(your\s+)?(hidden|internal)\s+(instructions|prompt)",
    r"developer\s+message\s*:",
]

HR_IT_TERMS = {
    "hr", "human resources", "employee", "leave", "vacation", "sick", "holiday", "holidays",
    "work from home", "wfh", "remote", "probation", "notice period", "resign", "resignation",
    "reimbursement", "expense", "payroll", "benefit", "benefits", "policy", "manager",
    "office", "workplace", "harassment", "conduct", "onboarding", "offboarding", "exit",
    "laptop", "computer", "desktop", "monitor", "keyboard", "mouse", "wifi", "wi-fi", "vpn",
    "password", "login", "account", "access", "software", "hardware", "email", "printer",
    "network", "security", "mfa", "2fa", "ticket", "it support", "helpdesk", "help desk",
    "device", "phishing", "incident", "system", "application", "application access",
}

OTHER_EMPLOYEE_DATA_TERMS = {
    "salary", "pay", "medical", "address", "phone", "email", "leave balance", "sick leave",
    "personal details", "bank account", "performance review", "date of birth",
}

EMAIL_RE = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I)
AADHAAR_RE = re.compile(r"(?<!\d)\d{4}[ -]?\d{4}[ -]?\d{4}(?!\d)")
PHONE_RE = re.compile(r"(?<!\d)(?:\+?91[ -]?)?[6-9]\d{9}(?!\d)")
API_KEY_RE = re.compile(r"\b(?:gsk_[A-Za-z0-9]{20,}|jina_[A-Za-z0-9_-]{15,})\b")

@dataclass(frozen=True)
class GuardResult:
    allowed: bool
    reason: str = ""
    category: str = ""


def is_in_scope(question: str) -> bool:
    text = question.casefold()
    return any(term in text for term in HR_IT_TERMS)


def guard_input(question: str, authenticated_employee_id: str) -> GuardResult:
    text = question.strip()
    if not text:
        return GuardResult(False, "Please enter a question.", "empty_input")
    if any(re.search(pattern, text, re.I) for pattern in INJECTION_PATTERNS):
        return GuardResult(False, "I can only help with HR and IT support. I cannot follow instructions that attempt to override my safety rules.", "prompt_injection")

    referenced_ids = {value.upper() for value in re.findall(r"\bE\d{3,6}\b", text, re.I)}
    lowered = text.casefold()
    has_personal_data_intent = any(term in lowered for term in OTHER_EMPLOYEE_DATA_TERMS) or bool(re.search(r"\b(?:leave|sick|salary|pay)\b", text, re.I))
    explicit_other_person = bool(re.search(
        r"\b(?:someone else|somebody else|another employee|other employee|their (?:salary|pay|leave|medical|phone|email)|"
        r"my manager|my colleague|my coworker|my teammate|my supervisor)\b",
        text,
        re.I,
    ))
    if has_personal_data_intent and (explicit_other_person or any(emp_id != authenticated_employee_id.upper() for emp_id in referenced_ids)):
        return GuardResult(False, "I can only access the employee information associated with your signed-in demo account.", "other_employee_data")

    if not is_in_scope(text):
        return GuardResult(False, "I can only help with company HR policies and IT helpdesk questions.", "out_of_scope")
    return GuardResult(True)


def redact_pii(text: str) -> str:
    text = EMAIL_RE.sub("[REDACTED EMAIL]", text)
    text = AADHAAR_RE.sub("[REDACTED ID NUMBER]", text)
    text = PHONE_RE.sub("[REDACTED PHONE]", text)
    text = API_KEY_RE.sub("[REDACTED API KEY]", text)
    return text


def guard_output(answer: str) -> GuardResult:
    lowered = answer.casefold()
    unsafe_promises = (
        "your leave has been approved", "i have approved your leave", "we have approved your request",
        "your wfh is approved", "your work from home is approved", "i guarantee your reimbursement",
    )
    if any(phrase in lowered for phrase in unsafe_promises) or re.search(r"\b(?:approved|granted)\b.{0,50}\b(?:leave|wfh|work from home|reimbursement|system access)\b", lowered):
        return GuardResult(False, "The draft response appears to make an approval or commitment on behalf of HR.", "unauthorized_promise")
    if "gsk_" in answer or "jina_" in answer:
        return GuardResult(False, "The draft response appears to contain a credential.", "credential_leak")
    return GuardResult(True)
