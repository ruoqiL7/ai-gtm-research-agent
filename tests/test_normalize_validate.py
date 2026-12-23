import pytest

from lead_agent.normalize import company_key, linkedin_norm, registrable_domain
from lead_agent.schema import SearchTask
from lead_agent.schema import VerificationStatus as VS
from lead_agent.titles import classify
from lead_agent.validate import domain_matches, email_status, email_syntax_ok, provider_says


@pytest.mark.parametrize("raw,expected", [
    ("https://www.Northpeak.com/products?x=1", "northpeak.com"),
    ("shop.northpeak.com", "northpeak.com"),
    ("eu.northpeak.co.uk/about", "northpeak.co.uk"),
    ("", ""),
])
def test_registrable_domain(raw, expected):
    assert registrable_domain(raw) == expected


@pytest.mark.parametrize("raw,expected", [
    ("Northpeak Innovations Co., Ltd.", "northpeak innovations"),
    ("Lumora Group Limited", "lumora group"),
    ("深圳市某某科技有限公司", "深圳市某某科技"),
    ("Brightvolt Inc", "brightvolt"),
])
def test_company_key_strips_legal_suffixes_only(raw, expected):
    assert company_key(raw) == expected


def test_linkedin_norm():
    assert linkedin_norm("https://www.linkedin.com/in/Jane-Doe/?utm=x") == "linkedin.com/in/jane-doe"
    assert linkedin_norm("https://example.com/in/jane") == ""


@pytest.mark.parametrize("title,tier", [
    ("Head of Marketplace", 1), ("Director, E-commerce", 1), ("Marketplace Manager", 1),
    ("VP of Ecommerce & Digital", 1), ("E-commerce Manager", 2), ("Business Development Manager", 2),
    ("Key Account Manager", 2), ("Channel Sales Manager", 2), ("Co-Founder", 3), ("CEO", 3),
    ("Senior Software Engineer, Marketplace", None), ("Graphic Designer", None), ("", None),
])
def test_title_tiers(title, tier):
    assert classify(title).tier == tier


def test_email_syntax():
    assert email_syntax_ok("jane.doe@brand.com")
    for bad in ["jane@brand", "jane@@brand.com", "jane..doe@brand.com", "", None]:
        assert not email_syntax_ok(bad)


def test_domain_match_handles_subdomains_and_unknown():
    assert domain_matches("a@eu.brand.com", "https://www.brand.com") is True
    assert domain_matches("a@brand-mail.com", "brand.com") is False
    assert domain_matches("a@brand.com", None) is None


def test_provider_status_mapping():
    assert provider_says("Verified") == "verified"
    assert provider_says("undeliverable") == "invalid"
    assert provider_says("catch-all") == "unknown"


def test_syntax_and_domain_alone_never_verify():
    status, _ = email_status("jane@brand.com", company_domain="brand.com", provider_status=None, evidence_urls=[])
    assert status == VS.UNVERIFIED


def test_status_rules():
    kw = dict(company_domain="brand.com", evidence_urls=[])
    assert email_status(None, provider_status=None, **kw)[0] == VS.NOT_FOUND
    assert email_status("j@brand.com", provider_status="valid", **kw)[0] == VS.PROVIDER_VERIFIED
    assert email_status("j@other.com", provider_status="valid", **kw)[0] == VS.MANUAL_REVIEW
    assert email_status("j@brand.com", provider_status="bounced", **kw)[0] == VS.MANUAL_REVIEW
    assert email_status("j@brand.com", provider_status=None, company_domain="brand.com",
                        evidence_urls=["https://brand.com/team"])[0] == VS.OFFICIAL_WEBSITE
    assert email_status("j@brand.com", provider_status=None, company_domain="brand.com",
                        evidence_urls=["https://some-directory.com/brand"])[0] == VS.UNVERIFIED
    assert email_status("j@brand.com", provider_status="valid", conflicting_emails=True, **kw)[0] == VS.CONFLICTING


def test_task_validation():
    SearchTask(search_id="s1", mode="brand", request_text="x", brands=["Northpeak"])
    with pytest.raises(ValueError):
        SearchTask(search_id="s1", mode="brand", request_text="x")
    with pytest.raises(ValueError):
        SearchTask(search_id="s1", mode="category", request_text="x")
