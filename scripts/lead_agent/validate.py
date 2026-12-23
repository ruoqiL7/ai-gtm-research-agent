"""Deterministic checks. No AI judgement here: the same input always gets the same status.

Important: syntax and domain checks can only *rule an email out*. They never prove an address
exists. Only the provider's own verification (or the address being published on the company's
own website) can move a record above "Unverified".
"""
from __future__ import annotations

import re

from . import config
from .normalize import email_norm, host, registrable_domain
from .schema import VerificationStatus as VS

EMAIL_RE = re.compile(r"^[a-z0-9._%+'-]+@[a-z0-9-]+(\.[a-z0-9-]+)*\.[a-z]{2,}$")


def email_syntax_ok(email: str | None) -> bool:
    e = email_norm(email)
    return bool(e) and bool(EMAIL_RE.match(e)) and ".." not in e


def email_domain(email: str | None) -> str:
    e = email_norm(email)
    return e.split("@", 1)[1] if "@" in e else ""


def domain_matches(email: str | None, company_domain: str | None) -> bool | None:
    """True/False if comparable; None when we don't know the company's domain."""
    if not company_domain:
        return None
    return registrable_domain(email_domain(email)) == registrable_domain(company_domain)


def is_personal_email(email: str | None) -> bool:
    return email_domain(email) in set(config.load()["personal_email_domains"])


def is_role_mailbox(email: str | None) -> bool:
    local = email_norm(email).split("@", 1)[0]
    return local in set(config.load()["role_mailbox_prefixes"])


def provider_says(status: str | None) -> str:
    """Map a raw provider status to 'verified' / 'invalid' / 'unknown'."""
    s = (status or "").strip().lower()
    cfg = config.load()["provider_email_status"]
    if s in cfg["verified"]:
        return "verified"
    if s in cfg["invalid"]:
        return "invalid"
    return "unknown"


def on_official_site(url: str | None, company_domain: str | None) -> bool:
    return bool(url and company_domain) and registrable_domain(host(url)) == registrable_domain(company_domain)


def email_status(email: str | None, *, company_domain: str | None, provider_status: str | None,
                 evidence_urls: list[str], conflicting_emails: bool = False) -> tuple[VS, list[str]]:
    """Return (verification status, reasons). Rules are checked in this order."""
    if not email_norm(email):
        return VS.NOT_FOUND, ["no email found"]
    if conflicting_emails:
        return VS.CONFLICTING, ["sources disagree on this person's email"]
    if not email_syntax_ok(email):
        return VS.MANUAL_REVIEW, ["invalid email syntax"]
    p = provider_says(provider_status)
    if p == "invalid":
        return VS.MANUAL_REVIEW, [f"provider marked email as '{provider_status}'"]
    match = domain_matches(email, company_domain)
    if match is False:
        return VS.MANUAL_REVIEW, ["email domain differs from company domain"]
    reasons = [] if match else ["company domain unknown; domain not checked"]
    if p == "verified":
        return VS.PROVIDER_VERIFIED, reasons
    if any(on_official_site(u, company_domain) for u in evidence_urls):
        return VS.OFFICIAL_WEBSITE, reasons
    return VS.UNVERIFIED, reasons + ["no provider verification or official-site evidence"]
