# src/pharmeazor/store/models.py
"""Shared provenance schema. STABLE: add optional fields, never rename."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Language = Literal["fr", "ar", "en"]
# 1=ANPP, 2=ministry, 3=ANSM/DailyMed/EMA, 4=Algerian pro sites
AuthorityLevel = Literal[1, 2, 3, 4]
DocFormat = Literal["html", "pdf-text", "pdf-scan", "table"]
RobotsStatus = Literal["allowed", "manual", "n-a"]


class DocumentRecord(BaseModel):
    """Provenance card of one collected document."""

    model_config = ConfigDict(extra="forbid")  # a typo in a field name fails loudly

    doc_id: str = ""  # filled by the storage layer (M1), collectors leave it empty
    drug_name: str = Field(min_length=1)
    source_name: str = Field(min_length=1)  # "dzair-pharma", "medalgerie", "anpp", "ansm", ...
    source_url: str = Field(min_length=1)
    collected_at: datetime
    language: Language
    authority_level: AuthorityLevel
    format: DocFormat
    robots_status: RobotsStatus
    license_notes: str = ""
    source_version: str | None = None
