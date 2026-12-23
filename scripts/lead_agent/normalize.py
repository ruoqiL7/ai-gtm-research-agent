"""Normalisation helpers so the same company / person / domain compares as equal."""
from __future__ import annotations

import re
import unicodedata
from urllib.parse import urlparse

_SECOND_LEVEL = {"co", "com", "net", "org", "ac", "gov", "edu"}
_LEGAL_SUFFIXES = (
    r"incorporated|inc|llc|l\.l\.c|ltd|limited|corp|corporation|co|company|gmbh|plc|pte|pty|"
    r"ag|bv|b\.v|sa|s\.a|srl|s\.r\.l|kk|oy|ab|as|nv|sas|spa"
)
_CN_SUFFIXES = ("股份有限公司", "有限责任公司", "有限公司")


def clean_text(s: str | None) -> str:
    if not s:
        return ""
    s = unicodedata.normalize("NFKC", s)
    return re.sub(r"\s+", " ", s).strip()


def host(url_or_domain: str | None) -> str:
    """'https://www.Shop.Example.com/about?x=1' -> 'shop.example.com'."""
    s = clean_text(url_or_domain).lower()
    if not s:
        return ""
    if "://" not in s:
        s = "http://" + s
    h = urlparse(s).hostname or ""
    return h.removeprefix("www.")


def registrable_domain(url_or_domain: str | None) -> str:
    """Approximate registrable domain: 'shop.northpeak.co.uk' -> 'northpeak.co.uk', 'eu.northpeak.com' -> 'northpeak.com'."""
    h = host(url_or_domain)
    parts = h.split(".")
    if len(parts) <= 2:
        return h
    if len(parts[-1]) == 2 and parts[-2] in _SECOND_LEVEL:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def company_key(name: str | None) -> str:
    """Comparable company/brand name: drops case, punctuation and legal suffixes only.

    'Northpeak Innovations Co., Ltd.' -> 'northpeak innovations'. Words like 'Innovations' are kept on
    purpose: name similarity alone is not enough to merge two companies (the domain decides).
    """
    s = clean_text(name)
    for suf in _CN_SUFFIXES:
        s = s.replace(suf, "")
    s = s.lower()
    s = re.sub(r"[&+]", " and ", s)
    s = re.sub(r"[^\w\s]", " ", s)
    s = re.sub(rf"(\s+({_LEGAL_SUFFIXES}))+\s*$", "", " " + s.strip()).strip()
    return re.sub(r"\s+", " ", s)


def person_key(name: str | None) -> str:
    s = clean_text(name).lower()
    s = re.sub(r"[^\w\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def email_norm(email: str | None) -> str:
    return clean_text(email).lower()


def linkedin_norm(url: str | None) -> str:
    """'https://www.linkedin.com/in/Jane-Doe/?utm=x' -> 'linkedin.com/in/jane-doe'."""
    s = clean_text(url).lower()
    if not s:
        return ""
    if "://" not in s:
        s = "https://" + s
    p = urlparse(s)
    h = (p.hostname or "").removeprefix("www.")
    if not h.endswith("linkedin.com"):
        return ""
    path = p.path.rstrip("/")
    return f"linkedin.com{path}" if path else ""
