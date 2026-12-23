"""Data contracts.

`SearchTask` is what Claude Code produces from a natural-language request (Stage 1 - Define).
`RunFile` is what Claude Code writes after the Clay calls: brands, contacts and company channels,
each with where the data came from. Python validates both, so a malformed AI output fails loudly
instead of slipping into the lead list.
"""
from __future__ import annotations

from datetime import date
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator, model_validator


class SearchMode(str, Enum):
    CATEGORY = "category"   # Mode A: find brands for a category
    BRAND = "brand"         # Mode B: find contacts for given brands


class DataOrigin(str, Enum):
    LIVE_CLAY = "live_clay"
    LIVE_WEB = "live_web"
    MANUAL_REFERENCE = "manual_reference"
    SYNTHETIC = "synthetic"


class EntityType(str, Enum):
    BRAND_OWNER = "brand_owner"
    MANUFACTURER = "manufacturer"
    DISTRIBUTOR = "distributor"
    RETAILER = "retailer"
    UNKNOWN = "unknown"


class VerificationStatus(str, Enum):
    PROVIDER_VERIFIED = "Provider Verified"
    OFFICIAL_WEBSITE = "Published on Official Website"
    UNVERIFIED = "Unverified"
    CONFLICTING = "Conflicting Information"
    NOT_FOUND = "Not Found"
    MANUAL_REVIEW = "Needs Manual Review"


class ChannelType(str, Enum):
    PARTNERSHIP_EMAIL = "partnership_email"
    WHOLESALE_EMAIL = "wholesale_email"
    DISTRIBUTION_EMAIL = "distribution_email"
    BD_EMAIL = "bd_email"
    MARKETPLACE_EMAIL = "marketplace_email"
    INQUIRY_FORM = "inquiry_form"
    GENERAL_EMAIL = "general_email"


class Source(BaseModel):
    provider: str                      # "clay", "web", "manual", "synthetic"
    url: Optional[str] = None             # evidence link when there is one
    retrieved_at: date


class SearchTask(BaseModel):
    search_id: str
    mode: SearchMode
    request_text: str
    marketplace: Optional[str] = None     # free text, optional
    categories: List[str] = []
    keywords: List[str] = []
    brands: List[str] = []
    target_titles: List[str] = []
    result_count: int = Field(10, ge=1, le=200)
    extra_requirements: Optional[str] = None

    @model_validator(mode="after")
    def _mode_inputs(self):
        if self.mode == SearchMode.BRAND and not self.brands:
            raise ValueError("brand mode needs at least one brand")
        if self.mode == SearchMode.CATEGORY and not (self.categories or self.keywords):
            raise ValueError("category mode needs a category or keyword")
        return self


class Brand(BaseModel):
    brand_name: str
    company_name: Optional[str] = None
    parent_company: Optional[str] = None
    entity_type: EntityType = EntityType.UNKNOWN
    category: Optional[str] = None
    category_match: Optional[bool] = None          # does it fit the requested category?
    main_products: List[str] = []
    website: Optional[str] = None
    existing_marketplaces: List[str] = []       # only publicly documented ones
    official_contact_page: Optional[str] = None
    qualification_reason: Optional[str] = None
    sources: List[Source]
    data_origin: DataOrigin

    @field_validator("brand_name")
    @classmethod
    def _not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("brand_name is blank")
        return v.strip()


class Contact(BaseModel):
    brand_name: str                    # links to Brand.brand_name in the same run
    full_name: Optional[str] = None
    job_title: Optional[str] = None
    company: Optional[str] = None
    email: Optional[str] = None
    provider_email_status: Optional[str] = None   # raw value from Clay, kept as-is
    linkedin_url: Optional[str] = None
    phone: Optional[str] = None                   # public business phone only
    source: Source
    data_origin: DataOrigin


class CompanyChannel(BaseModel):
    brand_name: str
    channel_type: ChannelType
    value: str                         # email address or form URL
    source: Source
    data_origin: DataOrigin


class RunFile(BaseModel):
    task: SearchTask
    brands: List[Brand] = []
    contacts: List[Contact] = []
    channels: List[CompanyChannel] = []
    credits_used: Optional[float] = None
    started_at: Optional[str] = None
    finished_at: Optional[str] = None
