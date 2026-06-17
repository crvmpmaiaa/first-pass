"""The First Pass pipeline.

Five steps, deliberately separated so each is inspectable:

  1. triage      — classify the document and set a priority           (model call)
  2. review      — assess every clause against the playbook + redline (model call)
  3. (redlines come out of step 2, attached to each finding)
  4. escalate    — decide what a human must see                       (plain code)
  5. reply_draft — draft the response email to the counterparty       (model call)

Step 4 is deliberately NOT a model call. The human-in-the-loop gate is a simple,
auditable rule over the model's structured findings: if anything is marked
"escalate", a human sees it. The model advises; the rule decides.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Optional

import yaml
from anthropic import Anthropic

from . import config
from .models import Assessment, DocType, Finding, Review, Triage

_client = Anthropic()


def _parsed(response):
    """Pull the parsed pydantic object out of a messages.parse() response."""
    for block in response.content:
        if getattr(block, "type", None) == "text" and getattr(block, "parsed_output", None) is not None:
            return block.parsed_output
    raise ValueError("No parsed_output in response")


# --------------------------------------------------------------------------- #
# Step 1 — triage
# --------------------------------------------------------------------------- #

TRIAGE_SYSTEM = """You are the intake triage step of a legal contract-review \
assistant for PortSwigger, a software company that sells security-testing tools.

Classify the inbound document into one of:
- mutual_nda  : a non-disclosure / confidentiality agreement (mutual or one-way)
- order_form  : a customer order form, sales order, or short subscription agreement
- other       : anything else

Identify the counterparty (the other party, not PortSwigger). Set a priority:
- high   : large value, or clearly contains unusual / high-risk terms
- medium : standard commercial document
- low    : trivial or near-empty

Be concise in your reasoning."""


def triage(text: str) -> Triage:
    resp = _client.messages.parse(
        model=config.MODEL,
        max_tokens=1200,
        thinking={"type": "adaptive"},
        output_config={"effort": "medium"},
        system=TRIAGE_SYSTEM,
        messages=[{"role": "user", "content": f"Document:\n\n{text}"}],
        output_format=Triage,
    )
    return _parsed(resp)


# --------------------------------------------------------------------------- #
# Step 2-3 — review against playbook (with redlines)
# --------------------------------------------------------------------------- #

REVIEW_SYSTEM = """You are the clause-review step of a legal contract-review \
assistant for PortSwigger. You compare a contract against the company's playbook \
of standard positions and decide, for each relevant clause, whether it is:

- standard   : matches our standard position. No action.
- acceptable : deviates from standard but sits inside the "acceptable" band the
               playbook defines. Note it, but it does not need a lawyer.
- escalate   : falls into the playbook's "escalate" band, OR is a material clause
               that is missing entirely when it should be present. A human must see it.

Rules:
- Work clause by clause. For each playbook position that the contract touches (or
  should touch but does not), produce one finding.
- Use the playbook's `id` as the position_id. Use "other" only for a materially
  important clause with no matching playbook position.
- IMPORTANT: also catch OMISSIONS. If a playbook position describes something that
  should be present (e.g. an independent-development carve-out, or a data-processing
  addendum where personal data is clearly processed) and it is absent, that is an
  "escalate" finding with clause_quote left as "".
- Quote the actual contract text in clause_quote (a short, exact excerpt).
- For every "escalate" finding, and for "acceptable" findings where an edit would
  still improve our position, put the proposed edit in suggested_redline. Base it on
  the playbook's standard_redline for that position. Leave "" when no edit is needed.
- Do not invent issues. A clean contract should produce findings that are all
  "standard" (or no findings at all). Precision matters: a false escalation wastes a
  lawyer's time, but a missed escalation is worse.
- Some positions carry a `reference` to actual legislation. Where that position is
  relevant to your finding, cite the named statute or regulation in the rationale
  (e.g. "UCTA 1977 s.2(1)", "UK GDPR Art 28"). Only cite the reference given for that
  position — never invent or guess a citation, and don't add legal citations to
  positions that have none. Most positions are commercial preference, not law.

Be specific and concise in each rationale."""


def _playbook_prompt(playbook: dict) -> str:
    """Render the playbook into the prompt as readable text."""
    lines = [f"PLAYBOOK: {playbook.get('display_name', playbook.get('contract_type'))}", ""]
    for p in playbook.get("positions", []):
        lines += [
            f"[{p['id']}] {p['title']}",
            f"  standard:   {p['standard'].strip()}",
            f"  acceptable: {p['acceptable'].strip()}",
            f"  escalate:   {p['escalate'].strip()}",
            f"  standard_redline: {p['standard_redline'].strip()}",
        ]
        if p.get("reference"):
            lines.append(f"  reference:  {p['reference'].strip()}")
        lines.append("")
    return "\n".join(lines)


def review(text: str, playbook: dict) -> Review:
    user = f"{_playbook_prompt(playbook)}\n\n---\n\nCONTRACT TO REVIEW:\n\n{text}"
    resp = _client.messages.parse(
        model=config.MODEL,
        max_tokens=8000,
        thinking={"type": "adaptive"},
        output_config={"effort": "high"},   # correctness matters most here
        system=REVIEW_SYSTEM,
        messages=[{"role": "user", "content": user}],
        output_format=Review,
    )
    return _parsed(resp)


# --------------------------------------------------------------------------- #
# Step 4 — escalation decision (plain code, the human gate)
# --------------------------------------------------------------------------- #

def needs_human(review_result: Review) -> bool:
    return any(f.assessment == Assessment.escalate for f in review_result.findings)


# --------------------------------------------------------------------------- #
# Step 5 — draft reply to counterparty
# --------------------------------------------------------------------------- #

REPLY_SYSTEM = """You are drafting a short, professional email from PortSwigger's \
commercial team to the counterparty, responding to their contract.

- If there are proposed edits (redlines), summarise them politely as the changes
  we need before signing, grouped and in plain business English (not legalese).
- If there are no changes, send a brief note confirming the document is acceptable
  and we are happy to proceed to signature.
- Warm, concise, no jargon. Do not invent commercial terms. Sign off as
  "PortSwigger Commercial Team". Output only the email body."""


def reply_draft(triage_result: Triage, review_result: Review) -> str:
    redlines = [
        f"- {f.title}: {f.suggested_redline}"
        for f in review_result.findings
        if f.suggested_redline and f.assessment != Assessment.standard
    ]
    redline_text = "\n".join(redlines) if redlines else "(no changes required)"
    user = (
        f"Counterparty: {triage_result.counterparty}\n"
        f"Document type: {triage_result.doc_type.value}\n\n"
        f"Proposed changes:\n{redline_text}"
    )
    resp = _client.messages.create(
        model=config.MODEL,
        max_tokens=1500,
        thinking={"type": "adaptive"},
        output_config={"effort": "medium"},
        system=REPLY_SYSTEM,
        messages=[{"role": "user", "content": user}],
    )
    return "".join(b.text for b in resp.content if getattr(b, "type", None) == "text").strip()


# --------------------------------------------------------------------------- #
# Orchestration
# --------------------------------------------------------------------------- #

@dataclass
class Result:
    file: str
    model: str
    triage: Triage
    review: Review
    escalate: bool
    reply: str
    seconds: float
    findings_known_only: list = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "file": self.file,
            "model": self.model,
            "seconds": round(self.seconds, 1),
            "escalate": self.escalate,
            "triage": self.triage.model_dump(mode="json"),
            "findings": [f.model_dump(mode="json") for f in self.review.findings],
            "summary": self.review.summary,
            "reply": self.reply,
        }


def run(text: str, filename: str = "<input>") -> Result:
    """Run the full pipeline on one contract."""
    t0 = time.time()

    tri = triage(text)
    playbook = config.load_playbook(tri.doc_type.value)

    if not playbook:
        # No playbook for this type — we can't responsibly auto-clear it.
        rev = Review(findings=[], summary="No playbook available for this document type.")
        escalate = True
        reply = ("Thanks for sending this over — it falls outside the document types we "
                 "currently handle automatically, so a member of our team will review it "
                 "and come back to you.\n\nPortSwigger Commercial Team")
    else:
        rev = review(text, playbook)
        escalate = needs_human(rev)
        reply = reply_draft(tri, rev)

    return Result(
        file=filename,
        model=config.MODEL,
        triage=tri,
        review=rev,
        escalate=escalate,
        reply=reply,
        seconds=time.time() - t0,
    )
