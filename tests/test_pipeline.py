"""End-to-end checks of Stage 4 on the synthetic fixture (fictional data)."""
from pathlib import Path

import pytest

from lead_agent.pipeline import load_run, process

FIXTURE = Path(__file__).parent / "fixtures" / "synthetic_run.json"


@pytest.fixture(scope="module")
def r():
    return process(load_run(FIXTURE))


def contact(r, name):
    rows = r.contacts[r.contacts.full_name.str.replace(r"\s+", " ", regex=True) == name]
    assert len(rows) == 1, f"expected one row for {name}"
    return rows.iloc[0]


def test_brand_duplicates_merged_by_domain(r):
    assert r.stats["brand_duplicates_removed"] == 2          # VoltNest Inc. + website-less BrightPaw
    volt = r.brands[r.brands.brand_key == "voltnest.example"].iloc[0]
    assert "Amazon" in volt.existing_marketplaces and "Walmart" in volt.existing_marketplaces


def test_same_name_different_websites_flagged(r):
    lumio = r.brands[r.brands.brand_name == "Lumio"]
    assert len(lumio) == 2 and lumio.needs_review.all()
    assert lumio["issues"].str.contains("conflicting websites").all()


def test_retailer_is_not_treated_as_brand_owner(r):
    g = r.brands[r.brands.brand_name == "GadgetHub"].iloc[0]
    assert g.needs_review and "not a brand owner" in g["issues"]


def test_contact_duplicates_merged_but_people_kept_separate(r):
    ava = contact(r, "Ava Chen")
    assert ava.records_merged == 1 and ava.email_verification_status == "Provider Verified"
    assert (r.contacts.brand_key == "voltnest.example").sum() == 4   # four different people


def test_ceo_is_lower_priority_when_marketplace_head_exists(r):
    assert contact(r, "Ben Ortiz").relevant == False                 # noqa: E712


def test_founder_is_fallback_when_better_contact_unreachable(r):
    assert contact(r, "Fay Lin").reachable == False                   # noqa: E712
    eli = contact(r, "Eli Brooks")
    assert eli.relevant and eli.relevance.startswith("Fallback")


def test_irrelevant_title_not_counted(r):
    assert contact(r, "Cara Diaz").relevant == False                  # noqa: E712


def test_personal_email_removed(r):
    assert r.stats["personal_emails_removed"] == 1
    assert contact(r, "Fay Lin").email_verification_status == "Not Found"


@pytest.mark.parametrize("name,status", [
    ("Dan Park", "Needs Manual Review"),       # verified by provider, but wrong domain
    ("Hana Ito", "Needs Manual Review"),       # bad syntax
    ("Ian Wu", "Needs Manual Review"),         # provider: undeliverable
    ("Gus Reed", "Conflicting Information"),   # two different emails
    ("Eli Brooks", "Unverified"),              # catch-all is not verification
    ("Jo Kim", "Not Found"),
])
def test_verification_statuses(r, name, status):
    assert contact(r, name).email_verification_status == status


def test_unknown_brand_contact_needs_review(r):
    assert contact(r, "Jo Kim").needs_review


def test_channels_deduped_and_official(r):
    assert r.stats["channel_duplicates_removed"] == 1
    assert (r.channels.verification_status == "Published on Official Website").all()


def test_every_record_keeps_origin_and_date(r):
    for df in (r.brands, r.contacts, r.channels):
        assert df.data_origin.eq("synthetic").all()
        assert df.retrieved_at.notna().all()
