"""Stage 4 (Validate): turn a RunFile into clean brand, contact and channel tables.

Order of operations
  1. Brands: key by website domain (fallback: normalised name), merge duplicates, flag conflicts.
  2. Contacts: link to their brand, drop personal emails, classify titles.
  3. Contacts: merge duplicates within a brand (same email, LinkedIn URL or name).
  4. Contacts: verification status + relevance (founder/CEO only counts when nothing better exists).
  5. Channels: dedupe and give the same verification treatment.
Every record keeps its sources, retrieval date and data origin. Missing values stay empty and are
flagged; nothing is filled in by guessing.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from . import config
from .normalize import company_key, email_norm, linkedin_norm, person_key, registrable_domain
from .schema import EntityType, RunFile
from .schema import VerificationStatus as VS
from .titles import classify
from .validate import email_status, is_personal_email, is_role_mailbox, on_official_site

REVIEW_STATUSES = {VS.MANUAL_REVIEW.value, VS.CONFLICTING.value}


@dataclass
class RunResult:
    search_id: str
    brands: pd.DataFrame
    contacts: pd.DataFrame
    channels: pd.DataFrame
    stats: dict = field(default_factory=dict)


def _join(values) -> str:
    return "; ".join(dict.fromkeys(v for v in values if v))


# ----------------------------------------------------------------------------- brands
def _brands(run: RunFile) -> tuple[pd.DataFrame, dict[str, str], int]:
    # a record without a website joins the record with the same name that has one (if unambiguous)
    name_domains: dict[str, set] = {}
    for b in run.brands:
        if registrable_domain(b.website):
            name_domains.setdefault(company_key(b.brand_name), set()).add(registrable_domain(b.website))

    merged: dict[str, dict] = {}
    for b in run.brands:
        domain = registrable_domain(b.website)
        known = name_domains.get(company_key(b.brand_name), set())
        if not domain and len(known) == 1:
            domain = next(iter(known))
        key = domain or f"name:{company_key(b.brand_name)}"
        rec = merged.get(key)
        if rec is None:
            merged[key] = rec = {
                "brand_key": key, "brand_name": b.brand_name, "company_name": b.company_name,
                "parent_company": b.parent_company, "entity_type": b.entity_type.value,
                "category": b.category, "category_match": b.category_match,
                "main_products": list(b.main_products), "website": b.website, "domain": domain,
                "existing_marketplaces": list(b.existing_marketplaces),
                "official_contact_page": b.official_contact_page,
                "qualification_reason": b.qualification_reason,
                "sources": [], "retrieved_at": [], "data_origin": [], "flags": [], "aliases": set(),
                "_company_names": set(),
            }
        else:  # duplicate: fill gaps, keep the first non-empty value
            for f in ["company_name", "parent_company", "category", "website", "official_contact_page",
                      "qualification_reason"]:
                rec[f] = rec[f] or getattr(b, f)
            if rec["entity_type"] == EntityType.UNKNOWN.value:
                rec["entity_type"] = b.entity_type.value
            if rec["category_match"] is None:
                rec["category_match"] = b.category_match
            rec["main_products"] += b.main_products
            rec["existing_marketplaces"] += b.existing_marketplaces
        rec["aliases"].update({company_key(b.brand_name), company_key(b.company_name)} - {""})
        if b.company_name:
            rec["_company_names"].add(company_key(b.company_name))
        rec["sources"] += [s.url or s.provider for s in b.sources]
        rec["retrieved_at"] += [s.retrieved_at.isoformat() for s in b.sources]
        rec["data_origin"].append(b.data_origin.value)

    removed = len(run.brands) - len(merged)

    # same brand name under two different websites -> conflicting information
    by_name: dict[str, list[str]] = {}
    for key, rec in merged.items():
        by_name.setdefault(company_key(rec["brand_name"]), []).append(key)
    for keys in by_name.values():
        domains = sorted({merged[k]["domain"] for k in keys if merged[k]["domain"]})
        if len(domains) > 1:
            for k in keys:
                merged[k]["flags"].append(f"conflicting websites: {', '.join(domains)}")

    alias_to_key: dict[str, str] = {}
    rows = []
    for key, r in merged.items():
        for a in r.pop("aliases"):
            alias_to_key.setdefault(a, key)
        names = r.pop("_company_names")
        if len(names) > 1:
            r["flags"].append(f"conflicting company names: {', '.join(sorted(names))}")
        if not r["website"]:
            r["flags"].append("official website not found")
        if r["entity_type"] in (EntityType.RETAILER.value, EntityType.DISTRIBUTOR.value):
            r["flags"].append(f"entity is a {r['entity_type']}, not a brand owner")
        elif r["entity_type"] == EntityType.UNKNOWN.value:
            r["flags"].append("brand owner not confirmed")
        if r["category_match"] is False:
            r["flags"].append("does not match requested category")
        if not r["company_name"]:
            r["flags"].append("operating company not identified")
        r["main_products"] = _join(r["main_products"])
        r["existing_marketplaces"] = _join(r["existing_marketplaces"])
        r["sources"] = _join(r["sources"])
        r["retrieved_at"] = max(r["retrieved_at"]) if r["retrieved_at"] else None
        r["data_origin"] = _join(sorted(set(r["data_origin"])))
        serious = [f for f in r["flags"] if f.startswith(("conflicting", "entity is", "does not match"))]
        r["needs_review"] = bool(serious)
        r["issues"] = _join(r.pop("flags"))
        rows.append(r)
    return pd.DataFrame(rows), alias_to_key, removed


# ----------------------------------------------------------------------------- contacts
def _contacts(run: RunFile, brands: pd.DataFrame, alias_to_key: dict[str, str]) -> tuple[pd.DataFrame, dict]:
    domain_of = dict(zip(brands.brand_key, brands.domain)) if len(brands) else {}
    people: list[dict] = []
    index: dict[tuple, int] = {}          # (brand_key, kind, value) -> position in `people`
    personal_removed = 0

    for c in run.contacts:
        bkey = alias_to_key.get(company_key(c.brand_name)) or alias_to_key.get(company_key(c.company))
        flags = [] if bkey else ["brand not found in this run"]
        bkey = bkey or f"name:{company_key(c.brand_name)}"
        email = email_norm(c.email)
        if email and is_personal_email(email):
            email, personal_removed = "", personal_removed + 1
            flags.append("personal email removed (private contact detail)")
        keys = [(bkey, "email", email), (bkey, "li", linkedin_norm(c.linkedin_url)),
                (bkey, "name", person_key(c.full_name))]
        keys = [k for k in keys if k[2]]
        hit = next((index[k] for k in keys if k in index), None)
        src = c.source.url or c.source.provider
        if hit is None:
            hit = len(people)
            people.append({"brand_key": bkey, "full_name": c.full_name, "job_title": c.job_title,
                           "company": c.company, "emails": [], "provider_status": c.provider_email_status,
                           "linkedin_url": c.linkedin_url, "phone": c.phone, "evidence": [],
                           "sources": [], "retrieved_at": [], "data_origin": [], "flags": [], "merged": 0})
        else:
            p = people[hit]
            p["merged"] += 1
            for f, v in [("full_name", c.full_name), ("job_title", c.job_title), ("company", c.company),
                         ("linkedin_url", c.linkedin_url), ("phone", c.phone)]:
                p[f] = p[f] or v
            if c.provider_email_status and not p["provider_status"]:
                p["provider_status"] = c.provider_email_status
        p = people[hit]
        if email:
            p["emails"].append(email)
            if c.provider_email_status:  # keep the provider status that belongs to this email
                p.setdefault("_status_by_email", {})[email] = c.provider_email_status
        p["evidence"].append(c.source.url)
        p["sources"].append(src)
        p["retrieved_at"].append(c.source.retrieved_at.isoformat())
        p["data_origin"].append(c.data_origin.value)
        p["flags"] += flags
        for k in keys:
            index.setdefault(k, hit)

    rows = []
    for p in people:
        emails = list(dict.fromkeys(p["emails"]))
        email = emails[0] if emails else ""
        provider_status = p.get("_status_by_email", {}).get(email, p["provider_status"] if email else None)
        status, reasons = email_status(email, company_domain=domain_of.get(p["brand_key"]),
                                       provider_status=provider_status,
                                       evidence_urls=[u for u in p["evidence"] if u],
                                       conflicting_emails=len(emails) > 1)
        flags = p["flags"] + reasons
        if len(emails) > 1:
            flags.append(f"emails found: {', '.join(emails)}")
        if email and is_role_mailbox(email):
            flags.append("role mailbox attached to a person")
        if not p["job_title"]:
            flags.append("job title missing")
        if not p["linkedin_url"]:
            flags.append("LinkedIn not found")
        t = classify(p["job_title"])
        rows.append({
            "brand_key": p["brand_key"], "contact_type": "Individual", "full_name": p["full_name"],
            "job_title": p["job_title"], "department": t.department, "title_tier": t.tier,
            "company": p["company"], "email": email or None, "email_verification_status": status.value,
            "provider_email_status": provider_status, "linkedin_url": p["linkedin_url"], "phone": p["phone"],
            "sources": _join(p["sources"]), "retrieved_at": max(p["retrieved_at"]),
            "data_origin": _join(sorted(set(p["data_origin"]))), "records_merged": p["merged"],
            "issues": _join(flags),
        })
    df = pd.DataFrame(rows)
    if df.empty:
        return df, {"personal_emails_removed": personal_removed}

    # relevance: founder / CEO counts only when the brand has no *reachable* tier-1/2 contact
    df["reachable"] = df.email.notna() | df.linkedin_url.fillna("").astype(bool)
    best = df[df.reachable].groupby("brand_key").title_tier.min()
    def relevance(r):
        if pd.isna(r.title_tier):
            return "Not a target role", False
        tier = int(r.title_tier)
        if tier < 3:
            return f"Priority {tier}", True
        if best.get(r.brand_key, 99) < 3:
            return "Lower priority (better contact found)", False
        return "Fallback (founder/CEO)", True
    df[["relevance", "relevant"]] = df.apply(lambda r: pd.Series(relevance(r)), axis=1)
    df["needs_review"] = df.email_verification_status.isin(REVIEW_STATUSES) | df["issues"].str.contains(
        "brand not found", na=False)
    df["review_status"] = "New"
    df["outreach_status"] = "New"
    df = df.sort_values(["brand_key", "relevant", "title_tier"], ascending=[True, False, True],
                        na_position="last").reset_index(drop=True)
    return df, {"personal_emails_removed": personal_removed}


# ----------------------------------------------------------------------------- channels
def _channels(run: RunFile, brands: pd.DataFrame, alias_to_key: dict[str, str]) -> tuple[pd.DataFrame, int]:
    domain_of = dict(zip(brands.brand_key, brands.domain)) if len(brands) else {}
    seen: dict[tuple, dict] = {}
    for ch in run.channels:
        bkey = alias_to_key.get(company_key(ch.brand_name), f"name:{company_key(ch.brand_name)}")
        is_form = ch.channel_type.value == "inquiry_form"
        value = ch.value.strip() if is_form else email_norm(ch.value)
        k = (bkey, value)
        if k in seen:
            seen[k]["sources"].append(ch.source.url or ch.source.provider)
            continue
        if not is_form and is_personal_email(value):
            continue
        if is_form:
            official = on_official_site(value, domain_of.get(bkey))
            status = VS.OFFICIAL_WEBSITE if official else VS.UNVERIFIED
            reasons = [] if official else ["form is not on the company's own domain"]
        else:
            status, reasons = email_status(value, company_domain=domain_of.get(bkey), provider_status=None,
                                           evidence_urls=[ch.source.url] if ch.source.url else [])
        seen[k] = {"brand_key": bkey, "contact_type": "Company Channel", "channel_type": ch.channel_type.value,
                   "value": value, "verification_status": status.value,
                   "sources": [ch.source.url or ch.source.provider],
                   "retrieved_at": ch.source.retrieved_at.isoformat(), "data_origin": ch.data_origin.value,
                   "issues": _join(reasons)}
    rows = []
    for r in seen.values():
        r["sources"] = _join(r["sources"])
        rows.append(r)
    return pd.DataFrame(rows), len(run.channels) - len(rows)


# ----------------------------------------------------------------------------- entry point
def process(run: RunFile) -> RunResult:
    brands, alias_to_key, brand_dupes = _brands(run)
    contacts, cstats = _contacts(run, brands, alias_to_key)
    channels, channel_dupes = _channels(run, brands, alias_to_key)
    stats = {
        "brand_records_in": len(run.brands), "brand_duplicates_removed": brand_dupes,
        "contact_records_in": len(run.contacts),
        "contact_duplicates_removed": int(contacts.records_merged.sum()) if len(contacts) else 0,
        "channel_records_in": len(run.channels), "channel_duplicates_removed": channel_dupes,
        **cstats,
    }
    return RunResult(run.task.search_id, brands, contacts, channels, stats)


def load_run(path: str | Path) -> RunFile:
    return RunFile.model_validate(json.loads(Path(path).read_text(encoding="utf-8")))
