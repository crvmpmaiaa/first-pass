"""Typed shapes for what the engine produces.

These pydantic models are passed to the Anthropic SDK as `output_format`, so the
model is constrained to return exactly this structure — no brittle JSON parsing.
"""

from __future__ import annotations

from enum import Enum
from typing import List

from pydantic import BaseModel


class DocType(str, Enum):
    mutual_nda = "mutual_nda"
    order_form = "order_form"
    other = "other"


class Assessment(str, Enum):
    standard = "standard"      # matches our standard position — no action
    acceptable = "acceptable"  # deviates, but inside a band we accept without a lawyer
    escalate = "escalate"      # must be seen by a human


class Triage(BaseModel):
    """Step 1 output: what is this, and how urgent."""
    doc_type: DocType
    counterparty: str
    priority: str   # "low" | "medium" | "high"
    reasoning: str


class Finding(BaseModel):
    """One clause assessed against one playbook position."""
    position_id: str        # a playbook position id, or "other" if not in the playbook
    title: str
    assessment: Assessment
    clause_quote: str       # the contract text this is about ("" if the issue is an omission)
    rationale: str          # why this assessment, in plain English
    suggested_redline: str  # the proposed edit, or "" if none needed


class Review(BaseModel):
    """Steps 2-3 output: every relevant clause, assessed, with redlines."""
    findings: List[Finding]
    summary: str
